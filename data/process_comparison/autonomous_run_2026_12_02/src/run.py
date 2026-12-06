"""Fit on training, select on validation, and evaluate a frozen model once."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import math
from pathlib import Path

from project import (CANDIDATES, FEATURES, aware_timestamp, digest, dump, features,
                     fit, load_json, read_csv, selections, verify_inputs)

FREEZE = Path("outputs/model_frozen.json")
TEST_RUN = Path("outputs/test_run.json")
FROZEN_INPUTS = ("reports/pre_test_spec.md", "evidence/event_facts.json",
                 "evidence/history.json", "evidence/document_index.json",
                 "evidence/indexed_classifications.json", "evidence/race_start_evidence.json",
                 "evidence/local_race_dates.json", "evidence/access_log.json",
                 "input_manifest.json", "src/project.py", "src/run.py", "src/reconcile.py",
                 "src/predict.py")


def selected_events(events, split):
    return [event for event in events if event["split"] == split and not event["exclusions"]]


def roster_features(event, history):
    stamp = aware_timestamp(event["cutoff"])
    return [dict(row, features=features(row["rank"], row["driver_id"], row["constructor_id"],
                                       event["year"], stamp, event["race_date"], history))
            for row in event["roster"]]


def training_rows(events, history):
    for event in events:
        actual = set(event["actual"])
        for row in roster_features(event, history):
            yield dict(row, actual=int(row["driver_id"] in actual))


def aggregate(rows, side):
    hits = [row[f"{side}_hits"] for row in rows]
    if not hits:
        return None
    return dict(total_hits=sum(hits), mean_hits=sum(hits) / len(hits),
                perfect_races=hits.count(3), perfect_share=hits.count(3) / len(hits))


def evaluate(events, history, model):
    races, probabilities = [], []
    for event in events:
        actual = set(event["actual"])
        if len(actual) != 3:
            raise ValueError(f"{event['race_id']} lacks three distinct actual podium drivers")
        scored, reference = selections(roster_features(event, history), model)
        model_ids = [row["driver_id"] for row, _ in scored[:3]]
        reference_ids = [row["driver_id"] for row in reference]
        if len(set(model_ids)) != 3 or len(set(reference_ids)) != 3:
            raise ValueError("Both methods must select exactly three distinct drivers")
        races.append(dict(race_id=event["race_id"], year=event["year"], round=event["round"],
                          race=event["race"], cutoff=event["cutoff"],
                          actual="|".join(event["actual"]), model="|".join(model_ids),
                          reference="|".join(reference_ids),
                          model_hits=len(actual.intersection(model_ids)),
                          reference_hits=len(actual.intersection(reference_ids))))
        probabilities.extend(
            dict(race_id=event["race_id"], year=event["year"], round=event["round"],
                 driver_id=row["driver_id"], constructor_id=row["constructor_id"],
                 qualifying_rank=row["rank"], qualifying_status=row["status"],
                 probability=probability, actual=int(row["driver_id"] in actual),
                 model_selected=int(row["driver_id"] in model_ids),
                 reference_selected=int(row["driver_id"] in reference_ids))
            for row, probability in scored)
    n = len(probabilities)
    brier_terms, log_terms = [], []
    for record in probabilities:
        p, y = record["probability"], record["actual"]
        clipped = min(max(p, 1e-15), 1 - 1e-15)
        brier_terms.append((p - y)**2)
        log_terms.append(-math.log(clipped) if y else -math.log1p(-clipped))
    metrics = dict(races=len(races), candidate_driver_rows=n,
                   model=aggregate(races, "model"), reference=aggregate(races, "reference"),
                   brier=math.fsum(brier_terms) / n if n else None,
                   log_loss=math.fsum(log_terms) / n if n else None)
    return races, probabilities, metrics


def write_csv(path, records, fields=None):
    if fields is None:
        fields = list(records[0])
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def freeze(events, history):
    if TEST_RUN.exists() or FREEZE.exists():
        raise ValueError("A freeze or test record already exists. Keep the original run intact.")
    train, validation = (selected_events(events, split) for split in ("train", "validation"))
    if not train:
        raise ValueError("There are no qualifying-evidence-compliant training races")
    rows = list(training_rows(train, history))
    candidates = []
    for candidate in CANDIDATES:
        model = fit(rows, candidate)
        _, _, metrics = evaluate(validation, history, model)
        candidates.append(dict(model=model, metrics=metrics))
    selected = None
    if validation:
        selected = min(enumerate(candidates), key=lambda item: (
            -item[1]["metrics"]["model"]["total_hits"], item[1]["metrics"]["brier"], item[0]))[1]
    result = dict(status="selected" if selected else "validation_unavailable",
                  frozen_at_utc=now(), features=FEATURES, trained_through=max(r["race_date"] for r in train),
                  train_years=[2019, 2021], validation_years=[2022, 2023],
                  train_races=len(train), train_rows=len(rows), validation_races=len(validation),
                  selected=selected["model"] if selected else None,
                  inputs={name: digest(name) for name in FROZEN_INPUTS},
                  candidates=candidates)
    dump(FREEZE, result)
    if selected:
        races, probabilities, _ = evaluate(validation, history, selected["model"])
        write_csv("outputs/validation_predictions.csv", races)
        write_csv("outputs/validation_driver_probabilities.csv", probabilities)
    print(f"Frozen {result['status']} using {len(train)} training and {len(validation)} validation races.")


def checked_model():
    frozen = load_json(FREEZE)
    for name, value in frozen["inputs"].items():
        if digest(name) != value:
            raise ValueError(f"Frozen input hash mismatch: {name}")
    return frozen


def test(events, history):
    if TEST_RUN.exists():
        raise ValueError("Test execution already recorded. Read the original outputs.")
    frozen = checked_model()
    sample = selected_events(events, "test")
    if not frozen["selected"] or not sample:
        dump(TEST_RUN, dict(status="blocked", checked_at_utc=now(),
                            reason="Requires a validation-selected model and at least one verified test race",
                            eligible_test_races=len(sample), frozen_model_sha256=digest(FREEZE)))
        print("Test blocked by missing qualifying evidence or model selection.")
        return
    races, probabilities, metrics = evaluate(sample, history, frozen["selected"])
    write_csv("outputs/test_predictions.csv", races)
    write_csv("outputs/test_driver_probabilities.csv", probabilities)
    dump("outputs/test_metrics.json", metrics)
    paths = ("outputs/test_predictions.csv", "outputs/test_driver_probabilities.csv",
             "outputs/test_metrics.json")
    dump(TEST_RUN, dict(status="completed_evidence_subset", executed_at_utc=now(),
                        frozen_model_sha256=digest(FREEZE), eligible_test_races=len(sample),
                        outputs={name: digest(name) for name in paths}))
    print(f"Scored {len(races)} held-out races on the frozen evidence subset.")


def coverage(events, history):
    by_year = {}
    for year in range(2019, 2026):
        group = [event for event in events if event["year"] == year]
        accepted = [event for event in group if not event["exclusions"]]
        by_year[year] = dict(candidate_races=len(group), eligible_races=len(accepted),
                             cutoff_candidates=sum(len(event["roster"]) for event in accepted),
                             history_races=sum(event["year"] == year for event in history),
                             acceptable_target_sources=dict(Counter(
                                 event["target_reconciliation"] for event in accepted)))
    rows = [dict(race_id=event["race_id"], year=event["year"], round=event["round"],
                 race=event["race"], split=event["split"], local_race_date=event["race_date"],
                 cutoff=event.get("cutoff", ""), admitted=not event["exclusions"],
                 exclusions=" | ".join(event["exclusions"]),
                 official_roster_rows=len(event.get("roster", [])),
                 target_source=event["target_reconciliation"]) for event in events]
    dump("outputs/coverage.json", by_year)
    write_csv("outputs/event_coverage.csv", rows)


def verify_outputs():
    frozen = checked_model()
    record = load_json(TEST_RUN)
    if record["frozen_model_sha256"] != digest(FREEZE):
        raise ValueError("Frozen model changed since test execution")
    for path, expected in record.get("outputs", {}).items():
        if digest(path) != expected:
            raise ValueError(f"Recorded test output changed: {path}")
    if record["status"] == "completed_evidence_subset" and not frozen["selected"]:
        raise ValueError("Test outputs exist without a selected model")
    print("Raw inputs, freeze and recorded test output hashes verified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("coverage", "freeze", "test", "verify"))
    args = parser.parse_args()
    verify_inputs()
    if args.step == "verify":
        verify_outputs()
        return
    events = load_json("evidence/event_facts.json")
    history = load_json("evidence/history.json")
    {"coverage": coverage, "freeze": freeze, "test": test}[args.step](events, history)


if __name__ == "__main__":
    main()
