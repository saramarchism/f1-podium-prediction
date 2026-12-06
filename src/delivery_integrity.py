"""Verify delivered numerical artifacts; original document audit remains separate."""
import csv
import hashlib
import json
from pathlib import Path

from verified_momentum import decode_version

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'data/delivery/profile_v5.json'


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def verify_delivery():
    profile = json.loads((ROOT / PROFILE).read_text())
    if profile['profile'] != 'submission_numeric_v5' or profile['native_documents_bundled'] is not False:
        raise ValueError('Unexpected delivery verification contract')
    for path, digest in profile['files_sha256'].items():
        if sha(path) != digest:
            raise ValueError('Delivered artifact changed: ' + path)
    return profile


def load_delivery(profile):
    def read(path):
        with (ROOT / path).open(newline='') as stream:
            return list(csv.DictReader(stream))
    inputs = read(profile['input_csv'])
    calendar = {r['raceId']: (int(r['year']), int(r['round'])) for r in read('data/raw/races.csv')
                if 2019 <= int(r['year']) <= 2025}
    records = json.loads((ROOT / profile['history_json']).read_text())['versions']
    versions = [decode_version(record, calendar) for record in records]
    if len(inputs) != 2938 or len({r['raceId'] for r in inputs}) != 147:
        raise ValueError('Delivered prediction population differs from the original audit')
    if any(r['input_audit_passed'] != '1' for r in inputs):
        raise ValueError('Unverified original input flag')
    if len(calendar) != 152 or len(versions) != 151 or sum(len(v.rows) for v in versions) != 3018:
        raise ValueError('Delivered historical coverage differs from the original audit')
    if {v.race_id for v in versions} != set(calendar) - {max(calendar, key=calendar.get)}:
        raise ValueError('An earlier historical GP is missing')
    return inputs, calendar, versions
