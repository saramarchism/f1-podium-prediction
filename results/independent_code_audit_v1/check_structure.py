"""Read-only cross-checks of frozen data, feature arithmetic, and delivery bytes."""
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DERIVED = ROOT / "data/derived"
AUDIT = Path(__file__).parent
CANDIDATE = ROOT / "dist/sara_f1_submission_candidate"


def read(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def need(expression, detail):
    if not expression:
        raise ValueError(detail)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def indexed(rows, *columns):
    result = {tuple(row[col] for col in columns): row for row in rows}
    need(len(result) == len(rows), f"Duplicate key {columns}")
    return result


def partitions(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["raceId"]].append(row)
    return groups


def time(text):
    value = datetime.fromisoformat(text)
    need(value.utcoffset() is not None, f"Timezone missing: {text}")
    return value


def ranked(row):
    return int(row["position"]) if row["position"] else None


def rates(rows):
    positions = [ranked(row) for row in rows]
    valid = [position for position in positions if position is not None]
    return (len(valid), mean(valid) if valid else None,
            mean(position <= 3 if position is not None else False for position in positions) if rows else None,
            mean(position is None for position in positions) if rows else None)


def average(values):
    present = [value for value in values if value is not None]
    return mean(present) if present else None


def model_checks():
    inputs = read(DERIVED / "2019_2025_verified_inputs_v3.csv")
    core = indexed(read(DERIVED / "2019_2025_verified_core_v3.csv"), "raceId", "driverId")
    features = indexed(read(DERIVED / "2019_2025_momentum_features_v1.csv"), "raceId", "driverId")
    decisions = indexed(read(ROOT / "results/2019_2025_selection_v3_decisions.csv"), "raceId")
    drivers = indexed(read(ROOT / "data/raw/drivers.csv"), "driverId")
    teams = indexed(read(ROOT / "data/raw/constructors.csv"), "constructorId")
    calendar = {r["raceId"]: (int(r["year"]), int(r["round"]))
                for r in read(ROOT / "data/raw/races.csv") if 2019 <= int(r["year"]) <= 2025}
    ordered = sorted(calendar, key=calendar.get)
    groups = partitions(inputs)
    records = load(DERIVED / "2019_2025_historical_versions_v1.json")["versions"]
    versions = {r["raceId"]: r for r in records}
    need(len(versions) == len(records) and set(versions) == set(ordered[:-1]), "History coverage")
    need(set(calendar) == {key[0] for key in decisions}, "Incomplete decision ledger")
    excluded = set(calendar) - set(groups)
    need(excluded <= set(versions), "Excluded race absent from history")
    need(excluded == {key[0] for key, row in decisions.items() if row["decision"] != "included"}, "Decision mismatch")
    need(set(core) == set(features) == set(indexed(inputs, "raceId", "driverId")), "Feature/core/input key mismatch")
    raw_history = indexed([r for r in read(ROOT / "data/raw/results.csv") if r["raceId"] in versions],
                          "raceId", "driverId")
    histories = {}
    for rid, version in versions.items():
        rows = version["payload"]["rows"]
        valid_ranks = sorted(ranked(row) for row in rows if ranked(row) is not None)
        need(valid_ranks == list(range(1, len(valid_ranks) + 1)), ("history ranks", rid))
        need(all((ranked(row) is not None) == (row["result_status"] == "classified")
                 for row in rows), ("history status", rid))
        for row in rows:
            key = rid, row["driverId"]
            need(raw_history.pop(key)["constructorId"] == row["constructorId"], ("history team", key))
            need((row["driverId"],) in drivers and (row["constructorId"],) in teams, ("history ID", key))
        histories[rid] = rows
    need(not raw_history, "Missing historical entrants")
    race_counts, row_counts, missing = Counter(), Counter(), Counter()
    values_checked, first_round_carryover = 0, 0
    test_labels = {}
    cutoff_by_split = defaultdict(list)
    for rid in ordered:
        if rid not in groups:
            continue
        entrants = groups[rid]
        year, round_number = calendar[rid]
        split = "train" if year <= 2021 else "validation" if year <= 2023 else "test"
        cutoff = time(entrants[0]["cutoff_local"])
        cutoff_by_split[split].append(cutoff)
        need(sum(int(core[rid, row["driverId"]]["podium"]) for row in entrants) == 3, ("labels", rid))
        positions = [int(row["qualifying_position"]) for row in entrants if row["qualifying_position"]]
        need(len(positions) == len(set(positions)) and all(1 <= q <= 30 for q in positions), ("qualifying ranks", rid))
        prior = ordered[:ordered.index(rid)]
        need(all(time(versions[h]["published_at"]) < cutoff for h in prior), ("publication cutoff", rid))
        race_counts[split] += 1
        for row in entrants:
            did, tid = row["driverId"], row["constructorId"]
            key = rid, did
            feature = features[key]
            need(row["split"] == split and time(row["cutoff_local"]) == cutoff and int(row["year"]) == year, key)
            need((did,) in drivers and (tid,) in teams, ("unknown identity", key))
            need(all(core[key][k] == feature[k] == v for k, v in row.items()), ("input value mismatch", key))
            need(core[key]["target_verified"] == row["input_audit_passed"] == "1", ("audit flags", key))
            need(bool(row["qualifying_position"]) == (row["qualifying_status"] == "classified")
                 and (not row["qualifying_position"]) == (row["qualifying_position_missing"] == "1"), key)
            missing[split] += int(not row["qualifying_position"])
            row_counts[split] += 1
            if split == "test":
                test_labels[key] = core[key]["podium"]
            driver = [(h, r) for h in prior for r in histories[h] if r["driverId"] == did][-5:]
            team = [(h, [r for r in histories[h] if r["constructorId"] == tid])
                    for h in prior if calendar[h][0] == year]
            team = [(h, entries) for h, entries in team if entries]
            last_team = team[-5:]
            dn, df, dp, du = rates([r for _, r in driver])
            team_rates = [rates(rr) for _, rr in last_team]
            tn, tf, tp, tu = zip(*team_rates) if team_rates else ((), (), (), ())
            expected = {
                "driver_history_count": len(driver), "driver_classified_history_count": dn,
                "driver_recent_mean_classified_finish": df, "driver_recent_podium_rate": dp,
                "driver_recent_unclassified_rate": du, "team_recent_mean_classified_finish": average(tf),
                "team_recent_podium_rate": average(tp), "team_recent_unclassified_rate": average(tu),
                "team_history_gp_count": len(last_team), "team_recent_classified_gp_count": sum(n > 0 for n in tn),
                "team_recent_entry_count": sum(len(rr) for _, rr in last_team),
                "team_season_podium_rate": average([rates(rr)[2] for _, rr in team]),
                "team_season_gp_count": len(team),
            }
            first_round_carryover += int(round_number == 1 and bool(driver))
            for col, value in expected.items():
                stored = feature[col]
                need(stored == "" if value is None else bool(stored) and
                     math.isclose(value, float(stored), abs_tol=1e-12, rel_tol=0), (key, col))
                values_checked += 1
            used = [h for h in prior if h in {h for h, _ in driver + team}]
            need("|".join(used) == feature["history_raceIds"], ("history provenance", key))
            need("|".join(versions[h]["version_id"] for h in used) == feature["history_version_ids"], key)
            when = max((time(versions[h]["published_at"]) for h in used), default=None)
            need((time(feature["history_latest_publication"]) if feature["history_latest_publication"]
                  else None) == when, key)
    need(max(cutoff_by_split["train"]) < min(cutoff_by_split["validation"]) and
         max(cutoff_by_split["validation"]) < min(cutoff_by_split["test"]), "Temporal split overlap")
    summary = load(ROOT / "results/final_test_v2/summary.json")
    calculated = load(AUDIT / "metrics_original.json")
    stats = calculated["metrics"]
    need(stats == load(AUDIT / "metrics_candidate.json")["metrics"], "Candidate numerical metrics differ")
    for chosen, stem, summary_key in (("chosen", "predictions", "model_metrics"),
                                      ("reference", "reference_predictions", "reference_metrics")):
        folder = ROOT / "results/final_test_v2"
        rows = indexed(read(folder / (stem + ".csv")), "raceId", "driverId")
        before = indexed(read(folder / (stem + "_before_label_join.csv")), "raceId", "driverId")
        need({key: row["podium"] for key, row in rows.items()} == test_labels, "Saved final test label mismatch")
        need({key: {col: value for col, value in row.items() if col != "podium"}
              for key, row in rows.items()} == before, "Predictions changed during label join")
        for season, computed in [("all", stats[chosen]["all"]), *stats[chosen]["by_year"].items()]:
            stored = summary[summary_key] if season == "all" else summary["by_year"][season][
                "model" if chosen == "chosen" else "reference"]
            for field, expectation in {
                "races": computed["races"], "driver_rows": computed["rows"], "brier": computed["brier"],
                "log_loss": computed["log_loss"], "mean_podium_hits_out_of_3": computed["hits_per_race"],
                "exact_podium_membership_rate": computed["exact_podium_sets"] / computed["races"],
            }.items():
                need(math.isclose(stored[field], expectation, abs_tol=1e-14, rel_tol=0), (season, chosen, field))
    chosen, reference = (stats[name]["all"] for name in ("chosen", "reference"))
    delta = calculated["paired_race_hit_delta_distribution"]
    expected_counts = dict(hits=chosen["hits"], baseline_hits=reference["hits"],
                           exact_podium_gp=chosen["exact_podium_sets"],
                           baseline_exact_podium_gp=reference["exact_podium_sets"],
                           missed_podium_drivers=chosen["missed_podium_members"],
                           false_positives=chosen["extra_picks"],
                           improved_gp=sum(n for k, n in delta.items() if int(k) > 0),
                           worsened_gp=sum(n for k, n in delta.items() if int(k) < 0),
                           unchanged_gp=delta["0"])
    need(expected_counts == summary["counts"], "Count summary mismatch")
    per_race = indexed(read(ROOT / "results/final_test_v2/by_race.csv"), "raceId")
    need({key[0] for key in per_race} == set(chosen["hits_by_race"]), "Missing per-race record")
    for (rid,), row in per_race.items():
        hits = chosen["hits_by_race"][rid]
        baseline = reference["hits_by_race"][rid]
        need((hits, baseline, hits - baseline) == tuple(int(row[c]) for c in
             ("podium_hits", "baseline_hits", "hit_difference")), ("per-race hit mismatch", rid))
    return dict(races_by_split=race_counts, rows_by_split=row_counts, missing_ranks_by_split=missing,
                excluded_races_with_history=sorted(excluded), history_races=len(versions),
                history_rows=sum(map(len, histories.values())), independent_momentum_values_checked=values_checked,
                qualifying_values_compared=2 * len(inputs), season_opener_rows_with_prior_driver_history=first_round_carryover,
                target_and_before_label_join_match=True, saved_metric_summary_match=True,
                saved_per_race_counts_match=True)


def package_checks():
    profile_name = "data/delivery/profile_v4.json"
    profile = load(CANDIDATE / profile_name)
    manifest_names = ["qualifying_podium_v3", "historical_values_v1", "momentum_features_v1",
                      "model_selection_v1", "final_model_v2", "final_test_v2"]
    manifests = {name: load(ROOT / f"data/freezes/2019_2025_{name}.json")["source_sha256"]
                 for name in manifest_names}
    seen = {}
    for name, pins in manifests.items():
        for path, expected in pins.items():
            if path not in seen:
                seen[path] = digest((ROOT / path).read_bytes())
            need(seen[path] == expected, (name, path))
    with ZipFile(CANDIDATE.with_suffix(".zip")) as archive:
        entries = [item for item in archive.infolist() if not item.is_dir()]
        prefixes = {item.filename.split("/")[0] for item in entries}
        need(prefixes == {CANDIDATE.name}, "Unexpected ZIP root")
        files = {item.filename.split("/", 1)[1]: archive.read(item) for item in entries}
    need(len(files) == len(entries), "Duplicate ZIP path")
    need(set(files) == {profile_name} | set(profile["files_sha256"]), "Unexpected ZIP inventory")
    need(all(content == (CANDIDATE / path).read_bytes() for path, content in files.items()), "ZIP/candidate drift")
    need(all(digest(files[path]) == expected for path, expected in profile["files_sha256"].items()),
         "Candidate hash mismatch")
    native_names = [p for p, content in files.items() if content.startswith(b"%PDF-")
                    or p.lower().endswith((".pdf", ".png", ".jpg", ".jpeg"))]
    html = [p for p in files if p.endswith(".html")]
    need(not native_names and all(p.startswith("web/") for p in html), "Unexpected native body")
    frozen_equal = [path for path in files if path in seen and digest(files[path]) == seen[path]]
    required_equal = [profile["input_csv"], profile["history_json"], profile["feature_csv"],
                      "models/final_momentum_v2.joblib", "models/final_qualifying_reference_v2.joblib",
                      "src/momentum.py", "src/momentum_model.py", "src/podium_model.py"]
    required_equal += [f"results/final_test_v2/{file}.csv" for file in (
        "predictions", "reference_predictions", "predictions_before_label_join",
        "reference_predictions_before_label_join")]
    need(set(required_equal) <= set(frozen_equal), "Core frozen byte preservation mismatch")
    need(files["src/prediction_agent.py"] == (ROOT / "src/prediction_agent.py").read_bytes(),
         "Inherited scientific scoring code mismatch")
    subset = list((ROOT / "data/official").glob("extended/1121/index.html"))[0]
    index_text = subset.read_text()
    anchor = index_text.index("2024 Bahrain Grand Prix - Final Qualifying Classification.pdf")
    snippet = index_text[anchor:anchor + 3500]
    need(re.search(r"01\.03\.24\s+20:46", snippet), "Could not locate Bahrain index timestamp")
    return dict(original_pins_by_manifest={name: len(pins) for name, pins in manifests.items()},
                original_distinct_pins=len(seen), package_pins=len(profile["files_sha256"]),
                zip_files=len(files), zip_pdf_or_image_members=native_names, zip_html_members=html,
                byte_identical_delivered_paths_at_original_pinned_locations=len(frozen_equal),
                required_exact_core_paths=required_equal + ["src/prediction_agent.py"])


if __name__ == "__main__":
    print(json.dumps({"science": model_checks(), "delivery": package_checks()}, indent=2))
