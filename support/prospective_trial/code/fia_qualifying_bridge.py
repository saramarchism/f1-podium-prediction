"""Explicit experimental FIA qualifying bridge; never edits a core dataset or feed snapshot."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import unicodedata


def name_key(value):
    value = unicodedata.normalize('NFKD', value)
    return ''.join(c.lower() for c in value if c.isascii() and c.isalpha())


def entry_rows(text):
    # Race-eligible roster only: the separate FP1 reserve section is excluded.
    text = text.replace('\u00a0', ' ').split('In addition to the list')[0]
    rows = {}
    for line in text.splitlines():
        match = re.fullmatch(r'\s*(\d{1,4})\s+([A-Z]{3})\s+(.+?)\s+(AUS|GBR|ITA|NED|FRA|MON|THA|ESP|CAN|BRA|GER|ARG|MEX|FIN|NZL)\s+(.+?)\s*', line)
        if match:
            number, tla, name, nationality, team = match.groups()
            key = name_key(name)
            if key in rows:
                raise ValueError('Duplicate native entrant')
            rows[key] = dict(name=name, team_and_constructor=team)
    if len(rows) != 22:
        raise ValueError('Official race-eligible roster must contain22 distinct entrants')
    return rows


def final_rows(text):
    text = text.replace('\u00a0', ' ')
    if not re.search(r'Title\s+Final\s+Qualifying\s+Classification', text, re.I):
        raise ValueError('Native document is not a final qualifying classification')
    if '2026' not in text or not re.search(r'ABU\s+DHABI\s+GRAND\s+PRIX', text, re.I):
        raise ValueError('Wrong native qualifying event')
    rows = []
    for line in text.splitlines():
        match = re.fullmatch(r'\s*(\d{1,2})\s+(\d{1,3})\s+([A-Za-zÀ-ž .\x27-]+)\s*', line)
        if match:
            position, number, name = match.groups()
            rows.append(dict(position=int(position), car_number=number, name=name.strip()))
    if len(rows) != 22 or sorted(r['position'] for r in rows) != list(range(1, 23)):
        raise ValueError('This limited bridge requires22 distinct ranked FIA entrants; exceptional statuses need separate review')
    if len({name_key(r['name']) for r in rows}) != 22:
        raise ValueError('Duplicate qualifying identity')
    return rows


def validate_manifest(manifest, directory, now, deadline):
    directory = Path(directory)
    if manifest.get('source_kind') != 'official_fia_final_qualifying' or manifest.get('event') != dict(year=2026, round=23):
        raise ValueError('Unexpected experimental source contract')
    for field in ['classification', 'entry_list', 'publication_index']:
        source = manifest[field]
        if not source['source_url'].startswith('https://www.fia.com/'):
            raise ValueError('Official FIA origin required')
        path = (directory / source['local_file']).resolve()
        if not path.is_relative_to(directory.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('FIA source integrity mismatch')
        retrieved = datetime.fromisoformat(source['retrieved_at'])
        if retrieved.tzinfo is None or retrieved > min(now, deadline):
            raise ValueError('FIA evidence captured after forecast/deadline')
    published = datetime.fromisoformat(manifest['published_at'])
    if published.tzinfo is None or published > min(now, deadline):
        raise ValueError('FIA final publication is after forecast/deadline')
    if manifest.get('first_final_reviewed') is not True or manifest.get('roster_reconciled') is not True:
        raise ValueError('First-final and entrant-roster review required')
    rows = manifest['qualifying_rows']
    if len(rows) != 22 or sorted(int(r['position']) for r in rows) != list(range(1, 23)):
        raise ValueError('Incomplete FIA qualifying population')
    refs = [r['Driver']['driverId'] for r in rows]
    if len(set(refs)) != 22:
        raise ValueError('Duplicate normalized FIA identity')
    for row in rows:
        if row.get('identity_source') != 'FIA entry list and qualifying; explicit stable-ID reconciliation':
            raise ValueError('Identity provenance missing')
    return rows


class FIAQualifyingFeed:
    """Change only the target qualifying input, keeping the original history feed."""
    def __init__(self, base_feed, manifest, directory, clock, deadline):
        self.base_feed = base_feed; self.manifest = manifest
        self.directory = Path(directory); self.clock = clock; self.deadline = deadline

    def table(self, year, kind='schedule', round_number=None, asof=None):
        if int(year) == 2026 and kind == 'qualifying' and int(round_number or 0) == 23:
            if asof is None or asof > self.deadline:
                raise ValueError('An explicit approved qualifying deadline is required')
            rows = validate_manifest(self.manifest, self.directory, self.clock(), asof)
            sources = []
            for key in ['classification', 'entry_list', 'publication_index']:
                s = self.manifest[key]
                sources.append(dict(source_url=s['source_url'], retrieved_at=s['retrieved_at'], sha256=s['sha256'],
                    snapshot_file=s['local_file'], source_kind='official_fia', native_body_distributed=False))
            return [dict(season='2026', round='23', QualifyingResults=rows)], sources
        return self.base_feed.table(year, kind, round_number, asof)
