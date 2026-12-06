"""Recompute evaluation metrics from saved rows using only the standard library."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_predictions(path):
    rows = {}
    groups = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as file:
        for record in csv.DictReader(file):
            race, driver, year = (int(record[key]) for key in ("raceId", "driverId", "year"))
            probability = float(record["probability"])
            pick, label = (int(record[key]) for key in ("top3_pick", "podium"))
            require((race, driver) not in rows, f"{path}: duplicate {race}/{driver}")
            require(0 <= probability <= 1 and pick in (0, 1) and label in (0, 1),
                    f"{path}: invalid value on {race}/{driver}")
            rows[race, driver] = (year, label)
            groups[race].append((driver, year, probability, pick, label))
    require(groups, f"{path}: no predictions")
    for race, entries in groups.items():
        require(len({row[1] for row in entries}) == 1, f"{path}: mixed years at {race}")
        require(sum(row[3] for row in entries) == sum(row[4] for row in entries) == 3,
                f"{path}: wrong pick or target count at {race}")
        require(min(row[2] for row in entries if row[3]) >=
                max(row[2] for row in entries if not row[3]), f"{path}: non-top-three pick at {race}")
    return rows, groups


def metrics(groups):
    hits = {race: sum(pick * label for _, _, _, pick, label in entries)
            for race, entries in sorted(groups.items())}
    total = sum(hits.values())
    probabilities = [(probability, label) for entries in groups.values()
                     for _, _, probability, _, label in entries]
    epsilon = 1e-15
    return {
        "races": len(groups), "rows": len(probabilities), "hits": total,
        "missed_podium_members": 3 * len(groups) - total,
        "extra_picks": 3 * len(groups) - total,
        "hits_per_race": total / len(groups),
        "membership_fraction": total / (3 * len(groups)),
        "hit_distribution": dict(sorted(Counter(hits.values()).items())),
        "exact_podium_sets": sum(value == 3 for value in hits.values()),
        "brier": math.fsum((p - y) ** 2 for p, y in probabilities) / len(probabilities),
        "log_loss": -math.fsum(math.log(max(epsilon, p if y else 1 - p))
                               for p, y in probabilities) / len(probabilities),
        "hits_by_race": hits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    base = args.project / "results/final_test_v2"
    output = {"inputs": {}, "metrics": {}, "method": {
        "membership": "Sum of intersections of saved three picks and three labels per GP.",
        "proper_scores": "Driver-row mean, natural logarithm, minimum true-class probability 1e-15.",
    }}
    models = {}
    for model, name in (("chosen", "predictions.csv"), ("reference", "reference_predictions.csv")):
        path = base / name
        rows, groups = read_predictions(path)
        models[model] = rows
        output["inputs"][model] = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        output["metrics"][model] = {
            "all": metrics(groups),
            "by_year": {year: metrics({race: entries for race, entries in groups.items()
                                      if entries[0][1] == year})
                        for year in sorted({value[0] for value in rows.values()})},
        }
    require(models["chosen"] == models["reference"], "Models do not share the same rows and labels")
    chosen, reference = (output["metrics"][model]["all"] for model in models)
    delta = [value - reference["hits_by_race"][race] for race, value in chosen["hits_by_race"].items()]
    output["paired_race_hit_delta_distribution"] = dict(sorted(Counter(delta).items()))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
