"""Reapply the documented model selection rules to the saved development rows."""
import csv
import json
from pathlib import Path

from recompute_metrics import metrics, read_predictions, require

ROOT = Path(__file__).resolve().parents[2]


def main():
    core = {}
    with (ROOT / "data/derived/2019_2025_verified_core_v3.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["split"] != "test":
                core[int(row["raceId"]), int(row["driverId"])] = (int(row["year"]), int(row["podium"]))

    def saved(path, years):
        keys, groups = read_predictions(ROOT / path)
        require(keys == {key: value for key, value in core.items() if value[0] in years},
                f"Development population mismatch: {path}")
        score = metrics(groups)
        return {key: score[key] for key in ("races", "rows", "hits", "hits_per_race", "brier")}

    def sort_key(result):
        return -result["hits"], result["brier"]

    v1 = "results/momentum_comparison_v1/"
    groups = ("qualifying", "qualifying_driver", "qualifying_team", "qualifying_driver_team")
    variant_scores = {key: saved(v1 + key + "_validation_predictions.csv", {2022, 2023}) for key in groups}
    incumbent = min(variant_scores, key=lambda group: sort_key(variant_scores[group]))
    require(incumbent == "qualifying_driver_team", "Original validation incumbent differs")
    v2 = "results/model_search_v2/"
    spec = json.loads((ROOT / "data/model_spec_momentum_v2.json").read_text())
    internal = {cfg["id"]: saved(v2 + cfg["id"] + "_internal_predictions.csv", {2020, 2021})
                for cfg in spec["candidates"]}
    winner = min(internal, key=lambda cfg: sort_key(internal[cfg]))
    challenger = saved(v2 + "challenger_validation_predictions.csv", {2022, 2023})
    adopted = sort_key(challenger) < sort_key(variant_scores[incumbent])
    selected = winner if adopted else "logistic_C1"
    stored = json.loads((ROOT / (v2 + "summary.json")).read_text())
    require(winner == stored["internal_winner"] and adopted == stored["challenger_adopted"]
            and selected == stored["selected_configuration"]["id"], "Selection record mismatch")
    print(json.dumps(dict(validation_variants=variant_scores, internal_candidates=internal,
                          incumbent=incumbent, internal_winner=winner, challenger_validation=challenger,
                          challenger_adopted=adopted, final_selected_configuration=selected), indent=2))


if __name__ == "__main__":
    main()
