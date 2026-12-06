"""Freeze the completed official historical-value audit; never overwrite it."""
import csv,hashlib,importlib.util,json
from collections import Counter
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FREEZE=ROOT/'data/freezes/2019_2025_historical_values_v1.json'
CSV='data/derived/2019_2025_historical_values_v1.csv'
VERSIONS='data/derived/2019_2025_historical_versions_v1.json'
def sha(file):return hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
def read(file):return list(csv.DictReader((ROOT/file).open()))
def verify(manifest):
 for file,digest in manifest['source_sha256'].items():
  if sha(file)!=digest:raise ValueError('Frozen historical evidence changed: '+file)

def main():
 if FREEZE.exists():
  verify(json.loads(FREEZE.read_text()));print('Historical values v1 hashes verified; no overwrite.');return
 selection=json.loads((ROOT/'data/freezes/2019_2025_qualifying_podium_v3.json').read_text());verify(selection)
 summary=json.loads((ROOT/'results/historical_result_local_version_summary.json').read_text())
 if summary['event_stages']!={'local_checkpoint_passed':151} or summary['remaining_events']!=0:raise ValueError('Historical checkpoint still incomplete')
 notice=json.loads((ROOT/'results/historical_result_notice_summary.json').read_text());cross=json.loads((ROOT/'results/historical_cross_event_inspection_summary.json').read_text())
 if notice['unresolved'] or cross['unresolved']:raise ValueError('Known notices remain unresolved')
 inventory=read('results/historical_result_inventory.csv');required={r['raceId'] for r in inventory};checks=read('results/historical_result_local_version_checks.csv')
 if len(required)!=151 or len(checks)!=151 or {r['raceId'] for r in checks}!=required:raise ValueError('Historical event cardinality differs')
 by_id={r['raceId']:r for r in checks};rows=read('results/historical_result_team_verified_rows.csv');raw=[r for r in read('data/raw/results.csv') if r['raceId'] in required]
 if len(rows)!=len(raw) or {(r['raceId'],r['driverId']) for r in rows}!={(r['raceId'],r['driverId']) for r in raw}:raise ValueError('Historical row population differs from recorded entrants')
 if len({(r['raceId'],r['driverId']) for r in rows})!=len(rows):raise ValueError('Duplicate historical row')
 calendar={r['raceId']:r for r in read('data/raw/races.csv')};raw_by_key={(r['raceId'],r['driverId']):r for r in raw};versions=[];output=[]
 for rid in sorted(required,key=lambda rid:(int(calendar[rid]['year']),int(calendar[rid]['round']))):
  check=by_id[rid];rr=[r for r in rows if r['raceId']==rid]
  if check['local_checks_passed']!='1' or datetime.fromisoformat(check['publication_utc_latest'])>=datetime.fromisoformat(check['next_prediction_cutoff']):raise ValueError('Unverified value/publication checkpoint')
  ranks=sorted(int(r['position']) for r in rr if r['position'])
  if len(ranks)<3 or ranks!=list(range(1,len(ranks)+1)):raise ValueError('Incomplete official numeric ranks')
  for r in rr:
   if r['result_status'] not in {'classified','not_classified','disqualified','did_not_start'} or (r['result_status']=='classified')!=bool(r['position']):raise ValueError('Rank/status semantics conflict')
   if r['constructor_identity_verified']!='1' or r['constructorId']!=raw_by_key[rid,r['driverId']]['constructorId']:raise ValueError('Constructor verification incomplete')
  version_id='history_values_v1_'+rid
  payload=dict(raceId=rid,published_at=check['publication_utc_latest'],rows=sorted([dict(driverId=r['driverId'],constructorId=r['constructorId'],position=r['position'],result_status=r['result_status'],source_file=r['source_file'],source_sha256=r['source_sha256']) for r in rr],key=lambda r:r['driverId']))
  version_sha=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  versions.append(dict(raceId=rid,year=calendar[rid]['year'],round=calendar[rid]['round'],version_id=version_id,published_at=check['publication_utc_latest'],publication_utc_earliest=check['publication_utc_earliest'],first_applicable_prediction=check['next_prediction_raceId'],certified=True,source_sha256=version_sha,rows=len(rr),payload=payload))
  output.extend({**r,'year':calendar[rid]['year'],'round':calendar[rid]['round'],'version_id':version_id,'version_source_sha256':version_sha,'publication_utc_latest':check['publication_utc_latest'],'historical_values_certified':1} for r in rr)
 keys=list(dict.fromkeys(k for r in output for k in r))
 with (ROOT/CSV).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(output)
 (ROOT/VERSIONS).write_text(json.dumps(dict(history_version='2019_2025_historical_values_v1',policy_file='data/historical_source_policy_v1.json',versions=versions),indent=2)+'\n')
 # Pin exact native sources, indices, visual/revision/population evidence and
 # generators. A later source change needs a new version, never silent rewriting.
 files={CSV,VERSIONS,'data/freezes/2019_2025_qualifying_podium_v3.json','data/freezes/2021_france_historical_result_v1.json','data/historical_source_policy_v1.json','data/official/history_2019_2025/fetch_manifest.json','data/official/history_2019_2025/visual_transcriptions.json','data/official/history_2019_2025/source_gaps/provisional_visual_reviews.json','data/official/history_2019_2025/user_supplied/manifest.json','results/historical_result_local_version_summary.json','results/historical_result_local_version_checks.csv','results/historical_result_team_verified_rows.csv','results/historical_result_notice_adjudications.csv','results/historical_result_notice_summary.json','results/historical_cross_event_inspection_reviews.csv','results/historical_cross_event_inspection_summary.json','results/historical_cross_event_inspection_inventory.json','results/historical_result_rank_semantics_reviews.csv','results/historical_result_rank_semantics_summary.json','results/historical_five_gap_comparison_rows.csv','results/historical_five_gap_content_reviews.csv'}
 files.update('data/raw/'+f+'.csv' for f in ['drivers','constructors','races','circuits','results'])
 files.update(r['index_file'] for r in inventory)
 files.update(r['source_file'] for r in output)
 for r in output:
  files.update(r[k] for k in ['withdrawal_source_file','qualifying_source_file','revision_source_file'] if r.get(k))
 for file in (ROOT/'data/official/history_2019_2025/remaining_support').iterdir():
  if file.is_file():files.add(str(file.relative_to(ROOT)))
 for file in (ROOT/'data/official/history_2019_2025').glob('*_native.txt'):files.add(str(file.relative_to(ROOT)))
 for r in json.loads((ROOT/'data/official/history_2019_2025/visual_transcriptions.json').read_text())['records']:files.add(r['image'])
 for name in ['49_audit_historical_result_content.py','51_check_local_historical_versions.py','52_review_historical_rank_semantics.py','58_review_historical_notices.py','59_review_historical_withdrawals.py','60_review_japan_2019_history.py','61_review_cross_event_inspections.py','62_review_usa_2022_history.py','63_summarize_remaining_history_gaps.py','64_reconcile_historical_value_availability.py','65_freeze_verified_history.py']:files.add('src/'+name)
 # Supplementary closures bind additional captures, native PDFs and row files.
 for name in ['japan_2019_revised_review.json','usa_2022_revised_review.json']:
  proof=json.loads((ROOT/'data/official/history_2019_2025/remaining_support'/name).read_text())['record'];files.update(proof['evidence_sha256'])
 france=json.loads((ROOT/'data/freezes/2021_france_historical_result_v1.json').read_text());files.update(france['source_sha256']);files.add(france['row_csv'])
 manifest=dict(history_version='2019_2025_historical_values_v1',status='closed_official_historical_value_verification',events=len(versions),rows=len(output),by_year=dict(sorted(Counter(r['year'] for r in inventory).items())),row_csv=CSV,versions_json=VERSIONS,source_policy='data/historical_source_policy_v1.json',qualifying_selection_version=selection['selection_version'],prediction_examples=selection['events'],historical_values_verified=True,qualifying_selection_modified=False,model_performance_used_for_admission=False,provisional_value_routes=['1019','1023','1025','1140'],dated_FIA_report_route=['1061'],native_final_PDF_publication_not_claimed_for_these_five=True,known_indexed_notices_reviewed=notice['resolved'],cross_event_inspection_sources_reviewed=cross['passed'],unresolved_value_availability_events=0,source_sha256={f:sha(f) for f in sorted(files)},scope_limit='Official indexed sources, dated complete reports and explicitly reviewed revisions in the retained corpus. No universal claim about every unindexed communication; provisional source labels retained.')
 FREEZE.write_text(json.dumps(manifest,indent=2)+'\n')
 (ROOT/'data/active_history.json').write_text(json.dumps(dict(history_version=manifest['history_version'],freeze_file=str(FREEZE.relative_to(ROOT)),row_csv=CSV,versions_json=VERSIONS),indent=2)+'\n')
 result={k:v for k,v in manifest.items() if k!='source_sha256'};result['generator']='src/65_freeze_verified_history.py';result['pinned_files']=len(files)
 (ROOT/'results/historical_values_v1_summary.json').write_text(json.dumps(result,indent=2)+'\n')
 report=['# Verified historical values — v1','','Generator: src/65_freeze_verified_history.py.','',f"Historical coverage: {len(versions)} prior Grand Prix, {len(output)} entrant observations; zero unresolved value-availability events. The final GP of 2025 is not needed as prior history for any prediction. Qualifying/target selection remains 147/152 GP.",'','## What is frozen','','Only historical driver/team identity, printed numeric rank or explicit NC/DQ/DNS, provenance and conservative availability times. No current-race outcome enters its own predictors. Known rank revisions are applied before their first applicable prediction. All rows from each GP retain one version and one chronological cutoff.','','## Explicit source routes','','- Standard cases: native FIA final plus indexed publication, independent entrant verification and resolved indexed notices.','- Britain 2019, Italy 2019, Russia 2019 and Mexico 2024: exact already published FIA provisional rank/status values, independently matching all twenty official final F1 entries. These source PDFs remain provisional. A later final never fills or changes an earlier missing value.','- Britain 2021: full dated FIA race report proves the twenty rank/status values were public; supplied native final and current official F1 result independently agree. Final-PDF publication minute is not claimed. The later Red Bull review was dismissed before Hungary.','- Japan 2019: full revised FIA Doc 51 image on dated FIA announcement.','- USA 2022: original native FIA Doc 62 plus dated official reversal, with all twenty reconstructed ranks independently matching the current official F1 result. No updated native PDF is claimed.','- Three withdrawn drivers have separately sourced DNS rows, explicitly distinguished from printed FIA rows.','','## Limits','','The freeze certifies historical values within the reviewed official-source corpus. It does not assert that every GP has a located final FIA PDF, that provisional documents became final, or that every unindexed communication has been discovered. The original source documents and failed HTTP 429 attempt are retained. The frozen qualifying policy is unchanged. Final-test performance was not inspected.','','Next: build as-of momentum from this version, validate season reset/cold starts and source timing, then compare the enhanced model on validation.']
 (ROOT/'results/historical_values_v1_report.md').write_text('\n'.join(report)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
