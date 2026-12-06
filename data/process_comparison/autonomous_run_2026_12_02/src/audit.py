"""Audit input keys, coverage, missing values, and join cardinalities."""
from collections import Counter
import json
from pathlib import Path

from project import MISSING, dump, grouped, keyed, read_csv, verify_inputs

KEYS = {
    "races": ("raceId",),
    "results": ("resultId",),
    "qualifying": ("qualifyId",),
    "drivers": ("driverId",),
    "constructors": ("constructorId",),
    "circuits": ("circuitId",),
    "pit_stops": ("raceId", "driverId", "stop"),
}


def main():
    verified = verify_inputs()
    dump("reports/input_verification.json", verified)
    tables = {name: read_csv(f"data/raw/{name}.csv") for name in KEYS}
    summary = {}
    for name, rows in tables.items():
        key = KEYS[name]
        lookup = keyed(rows, *key)
        summary[name] = dict(rows=len(rows), schema=list(rows[0]), key=key,
                             unique_keys=len(lookup), missing_by_field={
                                 col: sum(row[col] in MISSING for row in rows) for col in rows[0]})
    for fact, relationships in {
        "races": [("circuits", "circuitId")],
        "qualifying": [("races", "raceId"), ("drivers", "driverId"), ("constructors", "constructorId")],
        "results": [("races", "raceId"), ("drivers", "driverId"), ("constructors", "constructorId")],
        "pit_stops": [("races", "raceId"), ("drivers", "driverId")],
    }.items():
        summary[fact]["foreign_keys"] = {}
        for dimension, col in relationships:
            valid = {row[col] for row in tables[dimension]}
            summary[fact]["foreign_keys"][dimension] = {
                "matched": sum(row[col] in valid for row in tables[fact]),
                "unmatched_ids": sorted({row[col] for row in tables[fact] if row[col] not in valid}),
            }
    qualifying = grouped(tables["qualifying"], "raceId")
    results = grouped(tables["results"], "raceId")
    events = []
    for race in tables["races"]:
        if not 2019 <= int(race["year"]) <= 2025:
            continue
        race_id = race["raceId"]
        q = keyed(qualifying[race_id], "driverId")
        r = keyed(results[race_id], "driverId")
        common = q.keys() & r.keys()
        events.append(dict(year=race["year"], round=race["round"], race_id=race_id,
                           race=race["name"], qualifying_rows=len(q), result_rows=len(r),
                           both=len(common), qualifying_only=sorted(x[0] for x in q.keys()-r.keys()),
                           result_only=sorted(x[0] for x in r.keys()-q.keys()),
                           constructor_disagreement=sorted(x[0] for x in common
                                                           if q[x]["constructorId"] != r[x]["constructorId"]),
                           result_position_text=dict(Counter(row["positionText"] for row in r.values())),
                           missing_raw_qualifying_date=race["quali_date"] in MISSING))
    dump("reports/data_audit.json", dict(tables=summary, candidate_events=events))


if __name__ == "__main__":
    main()
