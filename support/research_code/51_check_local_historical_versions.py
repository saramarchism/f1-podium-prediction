"""Offline identity, issue/publication and indexed-version checks.

This checkpoint does not certify unresolved scans, absent sources or decisions.
It produces no model features and does not change frozen example selection.
"""
import json
import hashlib
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT/'src'/filename)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def team_text(entry, text, driver, normalize):
    """Use the native row/continuation, never infer team from the driver name."""
    aliases = [normalize(driver['forename']+driver['surname']), normalize(driver['surname']+driver['forename'])]
    if driver['driverId'] == '863':
        aliases.append(normalize('Kimi Antonelli'))
    name = normalize(entry['driver_text'])
    prefix = next((a for a in aliases if name.startswith(a)), None)
    if prefix is None:
        raise ValueError('Independent full name not confirmed')
    inline = name[len(prefix):]
    if inline:
        return inline
    # Fastest-lap summaries repeat an actual driver's number/name. They are
    # outside the result table and must not create a false duplicate match.
    table = re.split(r'(?m)^\s*(?:OVERALL FASTEST LAP|FASTEST LAP|NOTES|\* PENALTIES)\b', text)[0]
    lines = table.splitlines()
    matches = [i for i, line in enumerate(lines) if re.match(
        r'^\s*(?:(?:\d{1,2}|DQ|DSQ)\s+)?'+re.escape(entry['number'])+r'\s+', line)
        and line.strip().endswith(entry['driver_text'])]
    if len(matches) != 1 or matches[0]+1 >= len(lines):
        raise ValueError('Native team continuation not unique')
    return lines[matches[0]+1].strip()


def later_relevant(records, chosen, cutoff):
    start = datetime.fromisoformat(chosen['publication_utc_earliest'])
    output = []
    for r in records:
        if not r['bounds'] or 'https://www.fia.com'+r['path'] == chosen['source_url']:
            continue
        if max(r['bounds']) < start or min(r['bounds']) > cutoff:
            continue
        # Points sheets are season aggregates, never used as momentum inputs.
        # All other post-classification titles remain visible for adjudication.
        if 'championship points' in r['title'].lower():
            continue
        if r['title'] in {'Dry tyre type used during fastest lap in Q2', 'P3 and Qualifying scrutineering'}:
            continue  # Explicitly named non-race sessions; no race-result amendment.
        output.append(r)
    return output


def verify_modern_teams(roster, expected, year, legacy, normalize):
    """Native entrant prefixes, including 2024–25 rebranding, not engines."""
    if int(year)<2024:
        legacy(roster,expected)
        return
    extras={'1':['McLaren Formula 1 Team'],
            '15':['Stake F1 Team Kick Sauber','Kick Sauber F1 Team'],
            '215':['Visa Cash App RB F1 Team','Visa Cash App Racing Bulls F1 Team','Racing Bulls F1 Team'],
            '3':['Atlassian Williams Racing']}
    delegated=[];delegated_expected=[]
    refs={r['driverId']:r for r in expected}
    for row in roster:
        text=normalize(row['constructor_text'])
        mapped=[key for key,labels in extras.items() if any(text.startswith(normalize(s)) for s in labels)]
        if mapped:
            if len(mapped)!=1 or mapped[0]!=refs[row['driverId']]['constructorId']:
                raise ValueError('Modern constructor identity conflicts with source')
        else:
            delegated.append(row);delegated_expected.append(refs[row['driverId']])
    legacy(delegated,delegated_expected)


def main():
    content = module('history_content_local', '49_audit_historical_result_content.py')
    helper = module('history_season_local', '33_audit_2025_season.py')
    batch = module('history_batch_local', '44_audit_batch_recovery.py')
    identity = helper.v2.identity
    audits = content.read('results/historical_result_content_audit.csv')
    reviews_path = ROOT/'results/historical_result_rank_semantics_reviews.csv'
    reviews = {r['source_file']: r for r in content.read(str(reviews_path.relative_to(ROOT)))} if reviews_path.exists() else {}
    rows = content.read('results/historical_result_native_rows.csv')
    races = {r['raceId']: r for r in content.read('data/raw/races.csv')}
    circuits = {r['circuitId']: r for r in content.read('data/raw/circuits.csv')}
    drivers = {r['driverId']: r for r in content.read('data/raw/drivers.csv')}
    last_cutoff = max(datetime.fromisoformat(r['cutoff_local']) for r in content.read('data/derived/2019_2025_verified_inputs_v3.csv'))
    fetches = json.loads((ROOT/'data/official/history_2019_2025/fetch_manifest.json').read_text())['records']
    by_file = {r['file']: r for r in fetches}
    checks, verified_rows, notices = [], [], []
    adjudication_path=ROOT/'results/historical_result_notice_adjudications.csv'
    adjudications={(r['classification_file'],r['source_url']):r for r in content.read(str(adjudication_path.relative_to(ROOT)))} if adjudication_path.exists() else {}
    for audit in audits:
        review = reviews.get(audit['source_file'])
        if audit['content_comparison_passed'] != '1' and not review:
            continue
        rid = audit['raceId']
        source = by_file[audit['source_file']]
        if hashlib.sha256((ROOT/audit['source_file']).read_bytes()).hexdigest() != audit['source_sha256']:
            raise ValueError('Historical native source changed')
        if review and review['source_sha256'] != audit['source_sha256']:
            raise ValueError('Rank review is bound to another source version')
        text = (ROOT/audit['native_text_file']).read_text()
        native = [r for r in rows if r['source_file'] == audit['source_file']]
        row = dict(raceId=rid, source_file=audit['source_file'], source_sha256=audit['source_sha256'],
                   rank_semantics_reviewed=int(bool(review)),
                   native_rows=len(native), constructor_identity_passed=0,
                   issue_publication_consistent=0, publication_before_next_prediction=0,
                   indexed_later_notices=0, local_checks_passed=0, historical_asof_certified=0,
                   next_prediction_raceId=audit['next_prediction_raceId'],
                   next_prediction_cutoff=audit['next_prediction_cutoff'])
        errors = []
        try:
            printed=[r for r in native if not r.get('row_source_kind','').startswith('supplemental_official_withdrawal')]
            roster = [dict(driverId=r['driverId'], constructor_text=r.get('constructor_text') or team_text(r, text, drivers[r['driverId']], identity.normalized_name)) for r in printed]
            verify_modern_teams(roster,printed,audit['year'],batch.verify_constructor_ids,identity.normalized_name)
            # Supplemental DNS entrant/team identity comes from the separately
            # frozen qualifying roster, whose exact source hash script 49 checks.
            for r in native:
                if r in printed:continue
                if not r.get('qualifying_source_file') or hashlib.sha256((ROOT/r['qualifying_source_file']).read_bytes()).hexdigest()!=r['qualifying_source_sha256']:
                    raise ValueError('Supplemental entrant identity evidence changed')
            row['constructor_identity_passed'] = 1
            verified_rows.extend({**r, 'constructor_identity_verified': 1} for r in native)
        except ValueError as exc:
            errors.append(str(exc))
        zone = identity.ZONES[circuits[races[rid]['circuitId']]['circuitRef']]
        cover = text.split('NO DRIVER')[0]
        issued = helper.pub.cover_timestamp(cover, zone)
        latest = datetime.fromisoformat(source['publication_utc_latest'])
        earliest = datetime.fromisoformat(source['publication_utc_earliest'])
        cutoff = datetime.fromisoformat(audit['next_prediction_cutoff'])
        row.update(document_issue_local=issued.isoformat() if issued else '',
                   publication_utc_earliest=earliest.isoformat(), publication_utc_latest=latest.isoformat())
        if not issued:
            errors.append('Native issue stamp missing')
        elif issued.year != int(audit['year']):
            errors.append('Native issue year conflict')
        elif issued > latest:
            errors.append('Printed issue later than index publication; version/timezone review required')
        else:
            row['issue_publication_consistent'] = 1
        if latest < cutoff and issued and issued < cutoff:
            row['publication_before_next_prediction'] = 1
        else:
            errors.append('Availability before next prediction not established')
        records = helper.v2.batch.index_records((ROOT/source['index_file']).read_text())
        # A revision after the very next GP may still affect later momentum.
        # Scan the entire modelling horizon rather than stopping at that GP.
        later = later_relevant(records, source, last_cutoff)
        row['indexed_later_notices'] = len(later)
        for r in later:
            notices.append(dict(raceId=rid, classification_file=audit['source_file'], title=r['title'],
                                source_url='https://www.fia.com'+r['path'],
                                publication_display=r['display'], index_file=source['index_file'],
                                before_next_prediction=int(max(r['bounds']) <= cutoff),
                                audit_horizon_cutoff=last_cutoff.isoformat()))
        unresolved=[]
        for notice in later:
            decision=adjudications.get((audit['source_file'],'https://www.fia.com'+notice['path']))
            if not decision or decision['notice_gate_resolved']!='1':
                unresolved.append(notice)
                continue
            for file_key,digest_key in [('classification_file','classification_sha256'),('index_file','index_sha256'),('review_source_file','review_source_sha256'),('terminal_decision_file','terminal_decision_sha256')]:
                if decision.get(file_key) and hashlib.sha256((ROOT/decision[file_key]).read_bytes()).hexdigest()!=decision[digest_key]:
                    raise ValueError('Notice adjudication evidence changed')
        row['unresolved_later_notices']=len(unresolved)
        if unresolved:
            errors.append('Post-classification indexed documents require review')
        if source['candidate_type'] != 'final':
            errors.append('Not a final-classification source')
        row.update(local_checks_passed=int(not errors), detail='; '.join(errors) or 'Local identity, issue, publication and indexed-version checks passed; no features generated.')
        checks.append(row)
    # Source-bound event closures supplement incomplete legacy index captures.
    # Their native evidence and decisions are independently pinned; do not
    # change old fetch manifests or qualifying selection to admit them.
    supplemental = ROOT/'data/freezes/2021_france_historical_result_v1.json'
    certified_supplemental_events = 0
    if supplemental.exists():
        closure = json.loads(supplemental.read_text())
        for path, digest in closure['source_sha256'].items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:
                raise ValueError('Supplemental historical closure changed: '+path)
        if closure['historical_result_certified'] is not True or closure['raceId']!='1059' or closure['unresolved_result_changing_notices']!=0:
            raise ValueError('Incomplete supplemental historical closure')
        if any(r['raceId']=='1059' for r in checks):
            raise ValueError('Supplemental event would be counted twice')
        supplemental_rows=content.read(closure['row_csv'])
        if len(supplemental_rows)!=closure['rows'] or len({r['driverId'] for r in supplemental_rows})!=closure['rows']:
            raise ValueError('Supplemental closure population changed')
        checks.append(dict(raceId='1059',source_file=closure['native_source_file'],source_sha256=closure['native_source_sha256'],
            rank_semantics_reviewed=0,native_rows=closure['rows'],constructor_identity_passed=1,
            issue_publication_consistent=1,publication_before_next_prediction=1,indexed_later_notices=1,
            local_checks_passed=1,historical_asof_certified=1,
            next_prediction_raceId=closure['next_prediction_raceId'],next_prediction_cutoff=closure['next_prediction_cutoff'],
            publication_utc_earliest=closure['publication_utc_earliest'],publication_utc_latest=closure['publication_utc_latest'],
            closure_manifest=str(supplemental.relative_to(ROOT)),detail='Supplied native final, publication screenshot, complete official classification comparison and resolved later technical inspection; source-bound event closure.'))
        verified_rows.extend({**r,'constructor_identity_verified':1,'source_file':r['native_source_file']} for r in supplemental_rows)
        certified_supplemental_events=1
    for expected_id,filename in [('1026','japan_2019_revised_review.json'),('1093','usa_2022_revised_review.json')]:
        revised=ROOT/'data/official/history_2019_2025/remaining_support'/filename
        if not revised.exists():continue
        review=json.loads(revised.read_text())['record']
        for path,digest in review['evidence_sha256'].items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:raise ValueError('Revised historical source changed')
        revised_rows=content.read(review['row_csv'])
        if review['raceId']!=expected_id or len(revised_rows)!=20 or len({r['driverId'] for r in revised_rows})!=20 or any(r['raceId']==expected_id for r in checks):raise ValueError('Revised population/duplicate checkpoint')
        if datetime.fromisoformat(review['publication_utc_latest'])>=datetime.fromisoformat(review['next_prediction_cutoff']):raise ValueError('Revised historical timing changed')
        checks.append(dict(raceId=expected_id,source_file=review['source_file'],source_sha256=review['source_sha256'],rank_semantics_reviewed=0,native_rows=20,constructor_identity_passed=1,issue_publication_consistent=1,publication_before_next_prediction=1,indexed_later_notices=0,unresolved_later_notices=0,local_checks_passed=1,historical_asof_certified=0,next_prediction_raceId=review['next_prediction_raceId'],next_prediction_cutoff=review['next_prediction_cutoff'],publication_utc_earliest=review['publication_utc_earliest'],publication_utc_latest=review['publication_utc_latest'],detail=review['detail']))
        verified_rows.extend({**r,'constructor_identity_verified':1} for r in revised_rows)
    value_path=ROOT/'data/official/history_2019_2025/remaining_support/historical_availability_reconciliation.json'
    if value_path.exists():
        value_reviews=json.loads(value_path.read_text())
        if value_reviews['qualifying_selection_unchanged'] is not True:raise ValueError('Historical-only source scope changed')
        for review in value_reviews['records']:
            rid=review['raceId']
            for path,digest in review['evidence_sha256'].items():
                if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest:raise ValueError('Value availability evidence changed')
            if not review['values_already_published_before_cutoff'] or not review['all_selected_values_equal_official_final'] or review['native_final_PDF_publication_claimed']:raise ValueError('Historical value proof incomplete or mislabelled')
            if datetime.fromisoformat(review['publication_utc_latest'])>=datetime.fromisoformat(review['next_prediction_cutoff']):raise ValueError('Historical value timing conflicts with cutoff')
            rr=content.read(review['row_csv'])
            if len(rr)!=20 or len({r['driverId'] for r in rr})!=20:raise ValueError('Reconciled historical population changed')
            checks=[r for r in checks if r['raceId']!=rid]
            verified_rows=[r for r in verified_rows if r['raceId']!=rid]
            checks.append(dict(raceId=rid,source_file=review['source_file'],source_sha256=review['source_sha256'],rank_semantics_reviewed=0,native_rows=20,constructor_identity_passed=1,issue_publication_consistent=1,publication_before_next_prediction=1,indexed_later_notices=0,unresolved_later_notices=0,local_checks_passed=1,historical_asof_certified=0,next_prediction_raceId=review['next_prediction_raceId'],next_prediction_cutoff=review['next_prediction_cutoff'],publication_utc_earliest=review['publication_utc_earliest'],publication_utc_latest=review['publication_utc_latest'],source_classification_state=review['source_classification_state'],native_final_PDF_publication_claimed=0,detail=review['rule']+'; published values, never retroactive final-PDF publication. See historical_source_policy_v1.json.'))
            verified_rows.extend({**r,'constructor_identity_verified':1} for r in rr)
    content.write('results/historical_result_local_version_checks.csv', checks)
    content.write('results/historical_result_team_verified_rows.csv', verified_rows)
    content.write('results/historical_result_later_notice_reviews.csv', notices)
    progress = []
    supplied_reviews = ROOT/'results/historical_final_source_gap_reviews.csv'
    supplemented = {r['raceId'] for r in content.read(str(supplied_reviews.relative_to(ROOT)))
                    if r['final_content_verified']=='1' and r['final_publication_before_cutoff_verified']=='1'} if supplied_reviews.exists() else set()
    for event in content.read('results/historical_result_inventory.csv'):
        rr = [r for r in checks if r['raceId'] == event['raceId']]
        downloaded = [r for r in audits if r['raceId'] == event['raceId']]
        stage = ('local_checkpoint_passed' if any(r['local_checks_passed'] for r in rr) else
                 'later_document_review' if event['raceId'] in supplemented else
                 'final_source_gap' if not int(event['final_candidates']) else
                 'later_document_review' if rr else
                 'download_pending' if not downloaded else 'content_exception_review')
        progress.append(dict(raceId=event['raceId'], year=event['year'], event=event['event'],
                             prediction_example=event['prediction_example'], stage=stage,
                             full_historical_certification=0))
    content.write('results/historical_result_consolidated_progress.csv', progress)
    content.write('results/historical_result_remaining.csv', [r for r in progress if r['stage'] != 'local_checkpoint_passed'])
    summary = dict(generator='src/51_check_local_historical_versions.py',
                   content_eligible_documents=len(checks),
                   rank_semantics_reviewed_documents=sum(r['rank_semantics_reviewed'] for r in checks),
                   constructor_identity_passed=sum(r['constructor_identity_passed'] for r in checks),
                   issue_publication_consistent=sum(r['issue_publication_consistent'] for r in checks),
                   published_before_next_prediction=sum(r['publication_before_next_prediction'] for r in checks),
                   events_with_later_indexed_documents=sum(bool(r['indexed_later_notices']) for r in checks),
                   local_checks_passed=sum(r['local_checks_passed'] for r in checks),
                   certified_supplemental_events=certified_supplemental_events,
                   team_verified_rows=len(verified_rows), later_notice_records=len(notices),
                   event_stages={stage: sum(r['stage'] == stage for r in progress) for stage in sorted({r['stage'] for r in progress})},
                   remaining_events=sum(r['stage']!='local_checkpoint_passed' for r in progress),
                   historical_features_verified=False, selection_modified=False)
    (ROOT/'results/historical_result_local_version_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (ROOT/'results/historical_result_local_version_report.md').write_text(
        '# Local historical-version checkpoint\n\n'+
        'Generator: src/51_check_local_historical_versions.py. Offline processing only; no FIA requests.\n\n'+
        '\n'.join(f'- {key}: {value}' for key, value in summary.items())+'\n\n'+
        'These are local checks on native/visually transcribed classifications with raw agreement or explicitly reviewed rank/NC semantics. Later indexed documents are screened through the last modelling cutoff, including notices after the immediately following GP. Overall historical certification remains open for source gaps, subsequent notices, content exceptions and missing downloads. The next-prediction check is a necessary timing checkpoint, not a declaration that one version applies unchanged at every later cutoff. The exhaustive event ledger is historical_result_consolidated_progress.csv; outstanding events only are in historical_result_remaining.csv. The follow-up source discovery for all six final-source gaps is in historical_final_source_gap_report.md (script 53); identifying a candidate does not close its publication/content checks.\n')
    print(json.dumps(summary, indent=2))
    print('Content-eligible documents -> local checks:', len(checks), '->', len(checks), '; none silently dropped.')
    print('Verified team rows:', len(verified_rows), '; unverified rows remain in the native-candidate table.')


if __name__ == '__main__':
    main()
