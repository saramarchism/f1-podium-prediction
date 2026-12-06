"""CLI for the explicit, document-free numerical delivery profile."""
import argparse
import json
from delivery_agent import DeliveryAgent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument('--list', action='store_true')
    operation.add_argument('--race-id')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        agent = DeliveryAgent()
        value = agent.list_races() if args.list else agent.predict(args.race_id)
        print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError) as exc:
        parser.exit(2, str(exc) + '\n')


if __name__ == '__main__':
    main()
