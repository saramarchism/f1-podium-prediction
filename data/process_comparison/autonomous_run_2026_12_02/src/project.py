"""Shared input validation, temporal features and deterministic logistic regression."""
import csv
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path

MISSING = {"", r"\N"}
FEATURES = ("qualifying_quality", "has_classification_rank", "driver_recent_rate",
            "driver_history_fraction", "team_season_rate", "team_history_fraction")
CANDIDATES = (("qualifying", (0, 1), 0.02), ("history_low_penalty", tuple(range(6)), 0.005),
              ("history_high_penalty", tuple(range(6)), 0.05))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)
                          + "\n", encoding="utf-8")


def verify_inputs():
    manifest = load_json("input_manifest.json")
    for item in manifest:
        path = Path(item["file"])
        if (digest(path), path.stat().st_size, len(read_csv(path))) != (
                item["sha256"], item["bytes"], item["rows"]):
            raise ValueError(f"Original file does not match manifest: {path}")
    return manifest


def keyed(rows, *columns):
    lookup = {}
    for row in rows:
        key = tuple(row[column] for column in columns)
        if key in lookup:
            raise ValueError(f"Duplicate key {key} for {columns}")
        lookup[key] = row
    return lookup


def grouped(rows, column):
    lookup = defaultdict(list)
    for row in rows:
        lookup[row[column]].append(row)
    return lookup


def split_for(year):
    if 2019 <= year <= 2021:
        return "train"
    if 2022 <= year <= 2023:
        return "validation"
    if 2024 <= year <= 2025:
        return "test"
    raise ValueError(f"Season outside scope: {year}")


def aware_timestamp(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() is None:
        raise ValueError("Timestamps must include an explicit UTC offset")
    return stamp


def features(rank, driver_id, team_id, year, cutoff, event_date, history):
    # A same-day or current race cannot supply history even with corrupt timestamps.
    available = [race for race in history if race["race_date"] < event_date
                 and aware_timestamp(race["available_at"]) < cutoff]
    recent = [race for race in available if driver_id in race["participants"]]
    recent.sort(key=lambda race: race["race_date"])
    recent = recent[-5:]
    season = [race for race in available if race["year"] == year]
    driver_podiums = sum(driver_id in race["podium"] for race in recent)
    team_podiums = sum(race["podium_teams"].count(team_id) for race in season)
    return (1 / math.sqrt(rank) if rank is not None else 0.0, float(rank is not None),
            (driver_podiums + 1) / (len(recent) + 6), len(recent) / 5,
            (team_podiums + 1) / (2 * len(season) + 6), len(season) / 25)


def sigmoid(logit):
    if logit >= 0:
        return 1 / (1 + math.exp(-logit))
    adjusted = math.exp(logit)
    return adjusted / (1 + adjusted)


def fit(rows, candidate):
    name, columns, penalty = candidate
    x = [[row["features"][col] for col in columns] for row in rows]
    labels = [row["actual"] for row in rows]
    if len(set(labels)) != 2:
        raise ValueError("Development split must contain podium and other outcomes")
    n = len(x)
    means = [math.fsum(col) / n for col in zip(*x)]
    scales = [math.sqrt(math.fsum((value - mean)**2 for value in col) / n) or 1.0
              for col, mean in zip(zip(*x), means)]
    standardized = [tuple((value - mean) / scale for value, mean, scale
                          in zip(row, means, scales)) for row in x]
    intercept, weights = 0.0, [0.0] * len(columns)
    # The upper bound on the Hessian is at most (dimension + 1) / 4 plus L2.
    for _ in range(1200):
        intercept_gradient = 0.0
        gradient = [0.0] * len(columns)
        for row, actual in zip(standardized, labels):
            error = sigmoid(intercept + sum(w * v for w, v in zip(weights, row))) - actual
            intercept_gradient += error
            for index, value in enumerate(row):
                gradient[index] += error * value
        intercept -= 0.5 * intercept_gradient / n
        weights = [w - 0.5 * (g / n + penalty * w) for w, g in zip(weights, gradient)]
    return dict(name=name, columns=list(columns), penalty=penalty, mean=means,
                scale=scales, intercept=intercept, coefficients=weights)


def predict(model, values):
    return sigmoid(model["intercept"] + sum(
        weight * (values[column] - mean) / scale
        for column, mean, scale, weight in zip(
            model["columns"], model["mean"], model["scale"], model["coefficients"])))


def rank_key(row):
    return (row["rank"] is None, row["rank"] or 0, int(row["driver_id"]))


def selections(rows, model):
    if len(rows) < 3 or len({row["driver_id"] for row in rows}) != len(rows):
        raise ValueError("Selections require at least three unique driver IDs")
    reference = sorted(rows, key=rank_key)[:3]
    if reference[-1]["rank"] is None:
        raise ValueError("The reference requires three ranked qualifiers")
    scored = [(row, predict(model, row["features"])) for row in rows]
    scored.sort(key=lambda item: (-item[1], rank_key(item[0])))
    return scored, reference
