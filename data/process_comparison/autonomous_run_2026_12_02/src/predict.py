"""Predict podium membership for a sourced, post-fit race in the bundled archive."""
import argparse
import json

from project import aware_timestamp, digest, load_json, read_csv, selections
from run import FREEZE, checked_model, roster_features


def eligible_for_inference(event, frozen):
    if event["exclusions"]:
        raise ValueError("Race excluded by the publication/classification evidence checks")
    if event["year"] <= frozen["train_years"][-1]:
        raise ValueError("Demonstrations must be after the model-fitting seasons")
    if aware_timestamp(event["cutoff"]).date().isoformat() <= frozen["trained_through"]:
        raise ValueError("Prediction cutoff must follow the latest fitted race")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--race-id", help="Stable race ID printed by --list")
    operation.add_argument("--list", action="store_true", help="List evidence-eligible archived races")
    args = parser.parse_args()
    try:
        frozen = checked_model()
        if not frozen["selected"]:
            raise ValueError("A validation-selected model is unavailable")
        events = load_json("evidence/event_facts.json")
        by_id = {event["race_id"]: event for event in events}
        if args.list:
            print("Race ID  Season  Grand Prix")
            for event in events:
                if not event["exclusions"] and event["year"] > frozen["train_years"][-1]:
                    print(f"{event['race_id']:>7}  {event['year']}    {event['race']}")
            return
        if not args.race_id.isascii() or not args.race_id.isdecimal() or args.race_id not in by_id:
            raise ValueError("Unknown race ID. Use --list for the archive's eligible race IDs.")
        event = by_id[args.race_id]
        eligible_for_inference(event, frozen)
        history = load_json("evidence/history.json")
        names = {row["driverId"]: f"{row['forename']} {row['surname']}"
                 for row in read_csv("data/raw/drivers.csv")}
        scored, reference = selections(roster_features(event, history), frozen["selected"])
        q = event["qualifying_versions"][0]
        payload = {
            "race_id": event["race_id"],
            "race": f"{event['year']} {event['race']}",
            "local_cutoff": event["cutoff"],
            "first_final_qualifying_publication": q["published_local"],
            "fia_document_number": q["document_number"],
            "qualifying_source": q["source"]["url"],
            "model": frozen["selected"]["name"],
            "frozen_model_sha256": digest(FREEZE),
            "fit_through_season": frozen["train_years"][-1],
            "predicted_members": [
                {"driver_id": row["driver_id"], "driver": names[row["driver_id"]],
                 "qualifying_rank": row["rank"], "marginal_probability": p}
                for row, p in scored[:3]
            ],
            "reference_members": [names[row["driver_id"]] for row in reference],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
