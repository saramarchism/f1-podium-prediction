"""Strict native-text result comparison; this is not final as-of certification.

Unclassified drivers retain a missing rank. OCR/scans and source-version gaps
remain explicit rather than receiving raw positionOrder as a replacement.
"""
import csv
import hashlib
import importlib.util
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT/'data/official/history_2019_2025'


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT/'src'/filename)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def read(path):
    with (ROOT/path).open() as f:
        return list(csv.DictReader(f))


def write(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r)) or ['raceId', 'detail']
    with (ROOT/path).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def parse_rows(text):
    """Accept only printed ranks, explicit DQ, and rows under NC/DNS headings."""
    section = 'classified'
    out = []
    lines = text.splitlines()
    for line_index, line in enumerate(lines):
        line = line.strip()
        if re.match(r'^(?:OVERALL |POINTS ELIGIBLE |FASTEST LAP ELIGIBLE FOR POINTS|FASTEST LAP|NOTES|\* PENALTIES)', line):
            break
        if re.match(r'^NOT CLASSIFIED\b', line):
            section = 'not_classified'
            continue
        if re.match(r'^DISQUALIFIED\b', line):
            section = 'disqualified'
            continue
        if re.match(r'^(?:DID NOT START|NOT STARTED)\b', line):
            section = 'did_not_start'
            continue
        ranked = re.match(r'^(\d{1,2}|DQ|DSQ)\s+(\d{1,2})\s+([A-Za-zÀ-ž].*)$', line)
        unranked = re.match(r'^(\d{1,2})\s+([A-Za-zÀ-ž].*)$', line)
        if ranked:
            pos, car, name = ranked.groups()
            status = 'disqualified' if pos in {'DQ', 'DSQ'} else 'classified'
            out.append(dict(position=pos if status == 'classified' else '', number=car,
                            driver_text=name, result_status=status))
        elif section != 'classified' and unranked:
            car, name = unranked.groups()
            # Modern timing sheets put DQ/DNS in the following entrant/time
            # line under the general NOT CLASSIFIED heading. Read only that
            # row's continuation, never a later driver's or a penalty note.
            continuation = lines[line_index+1].strip() if line_index+1 < len(lines) else ''
            status = section
            if re.search(r'\b(?:DQ|DSQ)\s*$', continuation):
                status = 'disqualified'
            elif re.search(r'\bDNS\s*$', continuation):
                status = 'did_not_start'
            out.append(dict(position='', number=car, driver_text=name, result_status=section))
            out[-1]['result_status'] = status
    if not out:
        raise ValueError('No readable race rows')
    ranks = sorted(int(r['position']) for r in out if r['position'])
    if ranks != list(range(1, len(ranks)+1)):
        raise ValueError('Printed numeric ranks not contiguous')
    if len({r['number'] for r in out}) != len(out):
        raise ValueError('Duplicate car numbers')
    return out


def reviewed_scan(record, visual):
    if not visual or visual['source_file'] != record['file'] or visual['source_sha256'] != record['sha256']:
        raise ValueError('Visual review does not match native source')
    if not visual.get('visual_verification_complete') or visual['session'] != 'Race Final Classification':
        raise ValueError('Visual race-table review incomplete')
    if hashlib.sha256((ROOT/visual['image']).read_bytes()).hexdigest() != visual['image_sha256']:
        raise ValueError('Reviewed image changed')
    rows = visual['rows']
    ranks = sorted(int(r['position']) for r in rows if r['position'])
    if ranks != list(range(1, len(ranks)+1)) or len({r['number'] for r in rows}) != len(rows):
        raise ValueError('Invalid reviewed classification ranks/numbers')
    if any((r['result_status'] == 'classified') != bool(r['position']) for r in rows):
        raise ValueError('Reviewed rank and status contradict')
    return rows


def main():
    identity = module('history_identity', '07_compare_fia_qualifying.py')
    inventory = read('results/historical_result_inventory.csv')
    calendar = {r['raceId']: r for r in read('data/raw/races.csv')}
    drivers = read('data/raw/drivers.csv')
    raw = read('data/raw/results.csv')
    inputs = read('data/derived/2019_2025_verified_inputs_v3.csv')
    targets = {r['raceId']: r for r in inputs}
    order = lambda rid: (int(calendar[rid]['year']), int(calendar[rid]['round']))
    records = json.loads((DIR/'fetch_manifest.json').read_text())['records']
    visual_path = DIR/'visual_transcriptions.json'
    visuals = {r['source_file']: r for r in json.loads(visual_path.read_text())['records']} if visual_path.exists() else {}
    supplement_path=DIR/'remaining_support/withdrawal_population_reviews.json'
    supplements=json.loads(supplement_path.read_text())['records'] if supplement_path.exists() else []
    input_refs={(r['raceId'],r['driverId']):r for r in inputs}
    audits, rows, discrepancies = [], [], []
    for record in records:
        if record['status'] != 'downloaded':
            continue
        rid = record['raceId']
        path = ROOT/record['file']
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError('Source hash mismatch: '+str(path))
        pages = [(p.extract_text() or '').replace('\u00a0', ' ') for p in PdfReader(path).pages]
        text = '\n'.join(pages)
        text_file = DIR/(path.stem+'_native.txt')
        text_file.write_text(text)
        base = dict(raceId=rid, year=record['year'], title=record['title'],
                    source_file=record['file'], source_sha256=record['sha256'],
                    source_url=record['source_url'], candidate_type=record['candidate_type'],
                    publication_utc_latest=record['publication_utc_latest'],
                    native_text_file=str(text_file.relative_to(ROOT)),
                    content_comparison_passed=0, historical_asof_certified=0)
        try:
            visual = visuals.get(record['file'])
            if not visual and not any(re.search(r'\bLAPS\s+TIME\s+GAP\b', page) for page in pages[1:]):
                if any(re.search(r'\bQ1\b.*\bQ2\b', page) for page in pages[1:]):
                    raise ValueError('Wrong session: qualifying table under race title')
                raise ValueError('Scanned or unsupported race table; OCR/visual review required')
            norm = identity.normalized_name(text)
            event = calendar[rid]['name'].replace('Brazilian', 'Sao Paulo').replace('Mexican', 'Mexico City')
            aliases = [event, event.replace('Sao Paulo', 'Brazilian').replace('São Paulo', 'Brazilian').replace('Mexico City', 'Mexican')]
            if record['year'] not in text or not any(identity.normalized_name(e) in norm for e in aliases):
                raise ValueError('Native event/year not confirmed')
            parsed = reviewed_scan(record, visual) if visual else parse_rows('\n'.join(pages[1:]))
            native_row_count=len(parsed)
            added=[]
            for supplement in supplements:
                if supplement['source_file']!=record['file']:continue
                if supplement['source_sha256']!=record['sha256']:raise ValueError('Supplemental withdrawal native version changed')
                for file_key,digest_key in [('withdrawal_source_file','withdrawal_source_sha256'),('qualifying_source_file','qualifying_source_sha256')]:
                    if hashlib.sha256((ROOT/supplement[file_key]).read_bytes()).hexdigest()!=supplement[digest_key]:raise ValueError('Withdrawal evidence changed')
                q=input_refs[rid,supplement['driverId']]
                if q['classification_sha256']!=supplement['qualifying_source_sha256'] or q['constructorId']!=supplement['constructorId']:raise ValueError('Withdrawal entrant conflicts with frozen qualifying')
                if supplement['position']!='' or supplement['result_status']!='did_not_start':raise ValueError('Supplemental withdrawal must remain unranked DNS')
                added.append(supplement)
            supplemental_fields=('position','number','driver_text','result_status','row_source_kind','withdrawal_source_file','withdrawal_source_sha256','qualifying_source_file','qualifying_source_sha256')
            parsed=list(parsed)+[{k:s[k] for k in supplemental_fields} for s in added]
            base['extraction_method'] = 'Codex_visual_transcription' if visual else 'pypdf_native_text'
            base['visual_review_file'] = str(visual_path.relative_to(ROOT)) if visual else ''
            expected = {r['driverId']: r for r in raw if r['raceId'] == rid}
            seen = set()
            differences = []
            for entry in parsed:
                did = identity.identify_driver(entry, list(expected.values()), drivers)
                if did in seen:
                    raise ValueError('Duplicate stable driver ID')
                seen.add(did)
                ref = expected.get(did)
                if ref is None:
                    differences.append('official_driver_absent_raw:'+did)
                else:
                    if ref['number'] != entry['number']:
                        differences.append('car_number:'+did)
                    rawpos = ref['position'] if ref['position'] not in {'\\N', ''} else ''
                    if rawpos != entry['position']:
                        differences.append(f"classified_position:{did}:{entry['position']}!={rawpos}")
                rows.append(dict(raceId=rid, year=record['year'], driverId=did,
                                 constructorId=ref['constructorId'] if ref else '',
                                 constructor_identity_verified=0, **{k:entry[k] for k in ('position','number','driver_text','result_status','constructor_text') if k in entry},
                                 source_file=record['file'], source_sha256=record['sha256'],
                                 row_source_kind=entry.get('row_source_kind','printed_FIA_classification'),
                                 withdrawal_source_file=entry.get('withdrawal_source_file',''),
                                 withdrawal_source_sha256=entry.get('withdrawal_source_sha256',''),
                                 qualifying_source_file=entry.get('qualifying_source_file',''),
                                 qualifying_source_sha256=entry.get('qualifying_source_sha256',''),
                                 native_content_candidate_only=1))
            for did in sorted(set(expected)-seen):
                differences.append('raw_driver_absent_official:'+did)
            base.update(official_rows=native_row_count, supplemental_withdrawal_rows=len(added), comparison_rows=len(parsed), raw_rows=len(expected),
                        raw_comparison_differences=len(differences),
                        status='native_rows_match_raw' if not differences else 'differences_need_review',
                        content_comparison_passed=int(not differences))
            for detail in differences:
                discrepancies.append(dict(raceId=rid, source_file=record['file'], detail=detail))
            # Timing is recorded separately from content. No current-final version
            # is silently declared to have existed at every historical cutoff.
            later = [r for key, r in targets.items() if order(key) > order(rid)]
            next_target = min(later, key=lambda r: order(r['raceId']))
            deadline = datetime.fromisoformat(next_target['cutoff_local'])
            latest = datetime.fromisoformat(record['publication_utc_latest'])
            if any(datetime.fromisoformat(s['withdrawal_publication_utc'])>=deadline for s in added):raise ValueError('Withdrawal report unavailable before next prediction')
            base.update(next_prediction_raceId=next_target['raceId'], next_prediction_cutoff=deadline.isoformat(),
                        index_publication_before_next_prediction=int(latest < deadline))
            base['detail'] = 'Native row comparison only; constructor, issue/version and as-of revision audit pending.'
        except ValueError as exc:
            base.update(status='content_review_required', detail=str(exc))
        audits.append(base)
    write('results/historical_result_content_audit.csv', audits)
    write('results/historical_result_native_rows.csv', rows)
    write('results/historical_result_discrepancies.csv', discrepancies)
    events = []
    for event in inventory:
        rr = [r for r in audits if r['raceId'] == event['raceId']]
        matched = [r for r in rr if r['content_comparison_passed']]
        events.append({**event, 'downloaded_documents': len(rr),
                       'native_matching_documents': len(matched),
                       'next_action': ('source_gap_review' if not int(event['final_candidates']) else
                                       'download_pending' if not rr else
                                       'version_constructor_availability_review' if matched else 'native_content_review')})
    write('results/historical_result_event_progress.csv', events)
    counts = {key: sum(r['next_action'] == key for r in events) for key in sorted({r['next_action'] for r in events})}
    summary = dict(generator='src/49_audit_historical_result_content.py',
                   required_events=len(events), downloaded_documents=len(audits),
                   native_matching_events=sum(bool(r['native_matching_documents']) for r in events),
                   visually_reviewed_matching_documents=sum(r.get('extraction_method') == 'Codex_visual_transcription' and r['content_comparison_passed'] for r in audits),
                   native_candidate_rows=len(rows), discrepancy_records=len(discrepancies),
                   event_next_actions=counts,
                   failed_requests=[dict(raceId=r['raceId'], http_status=r.get('http_status')) for r in {r['source_url']:r for r in records}.values() if r['status']!='downloaded'],
                   prior_failed_attempts=sum(r['status']!='downloaded' for r in records),
                   historical_features_verified=False, frozen_prediction_selection_modified=False)
    summary['ocr_prepared_documents'] = len(list((DIR/'scans').glob('*_ocr.json')))
    (ROOT/'results/historical_result_content_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    report = [
        '# Historical result audit — work in progress', '',
        'Generators: scripts 47 (inventory), 48 (sequential collection), 49 (native comparison), 50 (local OCR preparation).', '',
        f"Required earlier GP: {len(events)}. Downloaded documents: {len(audits)}. Events with a source classification matching raw driver IDs, car numbers and printed ranks: {summary['native_matching_events']} (including {summary['visually_reviewed_matching_documents']} visually transcribed document).", '',
        '**These are content comparisons, not complete historical/as-of certification.** Constructor identity, cover issue/version, later revisions and the applicable result version at each prediction cutoff still require checking. Raw result positionOrder is never used to invent an official rank for NC/DQ.', '',
        'All five GP excluded as prediction examples remain in this historical inventory. The frozen selection and its chronological split are unchanged. No model or final-test performance was calculated.', '',
        '## Remaining event actions', '',
    ]
    report.extend(f'- {key}: {value}' for key, value in counts.items())
    report.extend(['', f"OCR-prepared documents: {summary['ocr_prepared_documents']}; candidates only, with full rendered pages and hashes. Some one-digit ranks are not reliably read, so no automatic rank reconstruction is permitted.", '',
        '## Source and retrieval exceptions', '',
        '- The earlier HTTP 429 attempt at Las Vegas 2023 is preserved. After a successful availability probe, collection resumed with five-second pauses; all main-queue downloads now succeeded. Unresolved current retrieval failures are listed separately in the JSON summary.',
        '- Six final-source gaps are listed in historical_result_inventory_summary.json. Provisional classifications, where available, remain provisional review evidence.',
        '- Mexico 2023 has an indexed race-final title whose enclosed table is qualifying. It is rejected as a race result; the distinct genuine race classification is retained.',
        '- Hungary 2021 includes an original and a corrected final classification. Differences in the older version must not be interpreted as raw dataset errors.',
        '- USA 2022 differs from current raw data (Alonso and subsequent places). The available PDF alone does not establish which later decision/version explains the difference; investigate before using it as history.',
        '- Missing raw positions can coexist with FIA numeric classified positions for retired drivers. Review source semantics; do not equate every retirement with NOT CLASSIFIED.', '',
        'Detailed differences: historical_result_discrepancies.csv. Per-document checks: historical_result_content_audit.csv. Exhaustive event queue: historical_result_event_progress.csv.', '',
        'The next offline checkpoint is in historical_result_local_version_report.md (script 51). Reviewed raw retirement/rank differences are in historical_result_rank_semantics_summary.json (script 52). Those follow-up reports distinguish completed local checks from outstanding source/version work.', '',
        '## Next step', '',
        'Review local source versions and scanned pages first. Resume only outstanding official downloads after the server limit clears, preserving failed-request evidence. Build momentum only after content, identity and as-of availability are resolved; no changes to the prediction-example selection are implied.',
    ])
    (ROOT/'results/historical_result_progress_report.md').write_text('\n'.join(report)+'\n')
    print(json.dumps(summary, indent=2))
    print('Downloaded documents -> audited:', len(audits), '->', len(audits), '; no silent document drops.')
    print('Native rows are review candidates, not a feature dataset. NC/DQ ranks remain missing.')


if __name__ == '__main__':
    main()
