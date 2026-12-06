"""Freeze an issued hybrid forecast and exact numerical/API evidence; omit native publications."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/experimental_fia_abu_dhabi_2026'
DEST=BASE/'frozen_trial_v1'
DELIVERY=ROOT/'dist/sara_f1_submission_v7'
SOURCES=ROOT/'private_archive/prospective_abu_dhabi_2026/sources'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def main():
    if DEST.exists():raise ValueError('Preserve the issued record; refusing to overwrite frozen trial')
    issued=json.loads((ROOT/'results/fia_qualifying_trial_preparation_2026_12_05/issued_forecast_2026_12_06.json').read_text())
    path=Path(issued['forecast_file']);result=json.loads(path.read_text())
    manifest_path=SOURCES/'fia_inputs_v1.json';manifest=json.loads(manifest_path.read_text())
    assert result['qualifying_manifest_sha256']==sha(manifest_path)
    created=datetime.fromisoformat(result['created_at']);cutoff=datetime.fromisoformat(result['qualifying_day_deadline'])
    assert datetime.fromisoformat(result['asof'])==cutoff and created < datetime.fromisoformat(result['scheduled_start'])
    assert created>cutoff # Honest Sunday issuance with Saturday information, not a backdated record.
    assert sum(r['selected'] for r in result['entrants'])==3 and len(result['entrants'])==22
    assert all('exp_2026_23' not in row['history_race_ids'] for row in result['entrants'])
    assert all(row['numeric_features']['team_season_gp_count']==22 for row in result['entrants'])
    model=json.loads((DELIVERY/'data/freezes/2019_2025_final_model_v2.json').read_text())
    assert result['model_sha256']==sha(DELIVERY/model['model_artifact'])
    sources=[];api={}
    for source in result['sources']:
        assert datetime.fromisoformat(source['retrieved_at'])<=cutoff
        native=source.get('source_kind')=='official_fia'
        file=SOURCES/source['snapshot_file'] if native else DELIVERY/'data/experimental/runtime_cache/jolpica'/source['snapshot_file']
        assert sha(file)==source['sha256']
        sources.append({**source,'included_body':not native,'verification':'reviewed target qualifying' if native else 'experimental API history/calendar'})
        if not native:api[source['snapshot_file']]=file
    DEST.mkdir();(DEST/'api_snapshots').mkdir()
    shutil.copyfile(path,DEST/'forecast_as_issued.json')
    for name,file in api.items():shutil.copyfile(file,DEST/'api_snapshots'/name)
    write(DEST/'source_metadata.json',sources)
    write(DEST/'qualifying_numerical_inputs.json',dict(event=manifest['event'],document_number=43,
        publication_display=manifest['publication_display'],publication_upper_bound=manifest['published_at'],
        publication_precision=manifest['publication_precision'],classification_sha256=manifest['classification']['sha256'],
        entry_list_sha256=manifest['entry_list']['sha256'],qualifying_rows=manifest['qualifying_rows'],
        identity_reconciliation=manifest['identity_reconciliation'],native_publications_included=False))
    for name in ['fia_qualifying_bridge.py','100_run_fia_qualifying_trial.py','101_prepare_fia_trial_inputs.py','102_preserve_fia_trial.py']:
        target=DEST/'code'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'src'/name,target)
    picked=[row for row in result['entrants'] if row['selected']]
    lines=['# Abu Dhabi2026: prospective experimental forecast','',
        'This is a separately recorded live-use experiment, not part of the frozen historical test. It uses official FIA final qualifying positions and the fixed project model with experimental current-season API history. No outcome is used or reported here.','',
        '## Timing and sources','',
        f"- Actual forecast issuance: **{created.astimezone(ZoneInfo('Europe/Rome')).isoformat()}** (Italy).",
        f"- Information cutoff: **{cutoff.astimezone(ZoneInfo('Europe/Rome')).isoformat()}** (Italy).",
        '- FIA final qualifying: Document43, displayed publication05 December2026 at19:35 CET. The recorded publication timestamp uses the end of that minute as a conservative bound, not an invented exact second.',
        '- Native PDF issue time22:33 Abu Dhabi is distinct from the index publication time. The final PDF and index were acquired on Saturday before the information deadline.',
        f"- The{len(sources)} recorded source acquisitions all precede the cutoff;{len(api)} distinct API bodies are retained here. Native FIA PDFs/HTML remain in the private source archive because general redistribution permission was not established.",
        '- Historical extension: the final2025 GP and all22 prior2026 GP, alongside151 originally verified historical GP. Team season momentum uses2026 only; driver form uses prior recorded entries.','',
        '## Predicted podium membership','',
        '| Driver | Model podium-membership probability | Qualifying position |','|---|---:|---:|']
    for row in picked:lines.append(f"| {row['driver']} | {row['probability']:.2%} | {row['qualifying_position']} |")
    lines+=['','These are three selected members, not a finishing-order prediction. Individual model probabilities need not sum to three and are not demonstrated calibrated probabilities for2026. A single future race does not validate general performance.','',
        '## Protocol and engineering record','',
        'Jolpica qualifying was unavailable when the alternative route was authorised, before scoring. The FIA final and official race-eligible entry list were reconciled by normalized names and constructors with stable historical IDs. Car numbers were not identity keys; the Kimi/Andrea Kimi spelling difference was explicitly mapped. Starting-grid information was not used.',
        'The first roster parser omitted NZL and therefore found21 rather than22 entrants. The population guard stopped the run before inference. Adding the missing nationality token restored Liam Lawson; eight source-bridge tests pass, including the NZL/reserve boundary, provisional rejection, source corruption and cutoff guards.',
        'A preparatory helper also imposed a stricter issue-before-cutoff condition. This was corrected to the existing runtime distinction between information cutoff and computation time: all used sources remain frozen before the Saturday cutoff, while issuance is recorded at its actual Sunday morning time before scheduled race start. The earlier helper is retained privately. The forecast was not issued on Saturday and is not backdated.',
        'The target qualifying evidence was reviewed against the native final and entry list. New historical API values still have weaker status/roster verification than the main FIA-audited core. No fixed scientific parameter, source admission in the main study, feature definition or consumed-test result changed.','',
        '## Reading the evidence','',
        '- `forecast_as_issued.json`: exact unchanged issued record, with all22 scores, inputs, contributing versions and source timestamps.',
        '- `qualifying_numerical_inputs.json`: factual transformed qualifying inputs and identity reconciliation; not a native publication mirror.',
        '- `source_metadata.json`: endpoint/document URLs, capture times and fingerprints, with native-body omissions disclosed.',
        '- `api_snapshots/`: exact API bodies used; `code/`: the separate input bridge and runner.',
        '- `receipt.json`: file fingerprints and unchanged scientific artifact checks. Hashes/local timestamps are provenance, not external time attestations.','',
        'API material is credited to Jolpica-F1 (https://api.jolpi.ca/ergast/f1), under its API-data CC BY-NC-SA4.0 terms (https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md; https://creativecommons.org/licenses/by-nc-sa/4.0/). Bodies are unchanged; endpoint/time/hash are retained. The API terms do not blanket-relicense unrelated code or FIA publications.','',
        'Any later race-outcome comparison must be recorded separately and must not rewrite this issued forecast.']
    text='\n'.join(lines)+'\n'
    for old,new in [('Abu Dhabi2026','Abu Dhabi 2026'),('Document43','Document 43'),('publication05','publication 05'),('December2026','December 2026'),('at19:35','at 19:35'),('time22:33','time 22:33'),('2026 only','2026 only'),('final2025','final 2025'),('all22','all 22'),('prior2026','prior 2026'),('alongside151','alongside 151'),('uses2026','uses 2026'),('found21','found 21'),('than22','than 22'),('for2026','for 2026'),('BY-NC-SA4.0','BY-NC-SA 4.0')]:text=text.replace(old,new)
    (DEST/'README.md').write_text(text)
    # Verify original scientific closure again after issuing and preserving.
    seen=set();originals={}
    def visit(name):
        if name in seen:return
        seen.add(name)
        for file,digest in json.loads((ROOT/name).read_text())['source_sha256'].items():
            assert sha(ROOT/file)==digest,file
            originals[file]=digest
            if file.startswith('data/freezes/') and file.endswith('.json'):visit(file)
    for seed in ['data/freezes/podium_agent_v3_sections.json','data/freezes/2019_2025_final_test_v2.json']:visit(seed)
    expected=json.loads((ROOT/'results/repository_layout_v7/zip_receipt.json').read_text())['sha256']
    assert sha(ROOT/'dist/sara_f1_submission_v7.zip')==expected
    receipt=dict(created_at=result['created_at'],information_asof=result['asof'],forecast_original_sha256=sha(path),
        forecast_preserved_byte_identically=sha(path)==sha(DEST/'forecast_as_issued.json'),
        original_frozen_artifacts_verified=len(originals),all_original_hashes_unchanged=True,delivery_v7_zip_unchanged=True,
        actual_issuance_date='2026-12-06',source_cutoff_date='2026-12-05',sources_all_captured_before_cutoff=True,
        historical_test_used_for_tuning=False,model_refitted=False,new_outcome_known_or_scored=False,
        scientific_model_sha256=result['model_sha256'],source_bridge_tests=8,
        files_sha256={str(path.relative_to(DEST)):sha(path) for path in DEST.rglob('*') if path.is_file()})
    write(DEST/'receipt.json',receipt)
    print(json.dumps(dict(bundle=str(DEST),actual_issued_at=result['created_at'],source_records=len(sources),api_bodies=len(api),
        memberships=[dict(driver=p['driver'],probability=p['probability']) for p in picked],original_frozen_artifacts_verified=len(originals)),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
