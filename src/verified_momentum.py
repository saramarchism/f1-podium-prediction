"""Import only source-bound, frozen historical versions into the momentum engine."""
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

from momentum import RaceResult, ResultVersion

ROOT = Path(__file__).resolve().parents[1]
HISTORY_FREEZE = 'data/freezes/2019_2025_historical_values_v1.json'
INPUT_FREEZE = 'data/freezes/2019_2025_qualifying_podium_v3.json'
INPUTS = 'data/derived/2019_2025_verified_inputs_v3.csv'


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read_csv(path):
    with (ROOT / path).open(newline='') as stream:
        return list(csv.DictReader(stream))


def verify_freeze(path):
    manifest = json.loads((ROOT / path).read_text())
    for file, digest in manifest['source_sha256'].items():
        if sha(file) != digest:
            raise ValueError('Frozen file changed: ' + file)
    return manifest


def decode_version(record, calendar):
    payload = record['payload']
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if digest != record['source_sha256']:
        raise ValueError('Historical payload digest mismatch')
    rid = record['raceId']
    if (payload['raceId'] != rid or payload['published_at'] != record['published_at']
            or len(payload['rows']) != record['rows']):
        raise ValueError('Historical version metadata mismatch')
    if calendar[rid] != (int(record['year']), int(record['round'])):
        raise ValueError('Historical calendar mismatch')
    if calendar[record['first_applicable_prediction']] <= calendar[rid]:
        raise ValueError('Invalid first applicable prediction')
    version = ResultVersion(
        rid, datetime.fromisoformat(record['published_at']), record['version_id'], digest,
        record['certified'], tuple(RaceResult(r['driverId'], r['constructorId'],
            int(r['position']) if r['position'] else None, r['result_status']) for r in payload['rows']))
    version.validate()
    return version


def load_verified():
    history = verify_freeze(HISTORY_FREEZE)
    selection = verify_freeze(INPUT_FREEZE)
    calendar = {r['raceId']: (int(r['year']), int(r['round']))
                for r in read_csv('data/raw/races.csv') if 2019 <= int(r['year']) <= 2025}
    inputs = read_csv(INPUTS)
    if len(inputs) != selection['rows'] or len({r['raceId'] for r in inputs}) != selection['events']:
        raise ValueError('Frozen prediction population mismatch')
    if any(r['input_audit_passed'] != '1' for r in inputs):
        raise ValueError('Unverified prediction input')
    records = json.loads((ROOT / history['versions_json']).read_text())['versions']
    versions = [decode_version(record, calendar) for record in records]
    if len(versions) != history['events'] or len({v.race_id for v in versions}) != len(versions):
        raise ValueError('Historical version population mismatch')
    # A full calendar is needed even for GP excluded as prediction examples.
    last_race = max(calendar, key=calendar.get)
    if {v.race_id for v in versions} != set(calendar) - {last_race}:
        raise ValueError('Incomplete prior-GP calendar')
    if sum(len(v.rows) for v in versions) != history['rows']:
        raise ValueError('Historical row population mismatch')
    return inputs, calendar, versions
