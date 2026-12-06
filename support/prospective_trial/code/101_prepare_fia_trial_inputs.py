"""Bind the actual native FIA final/entry list to stable historical identities, without scoring."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
from fia_qualifying_bridge import final_rows,name_key,validate_manifest,entry_rows as parse_entry_rows
from pypdf import PdfReader


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    folder=ROOT/'private_archive/prospective_abu_dhabi_2026/sources'
    destination=folder/'fia_inputs_v1.json'
    if destination.exists():raise ValueError('Refusing to overwrite an existing reviewed input manifest')
    discovery=json.loads((folder/'20261205T184112Z_documents.discovery.json').read_text())
    finals=[d for d in discovery['qualifying_documents'] if 'Final Qualifying Classification' in d['label']]
    if len(finals)!=1 or 'Doc 43 -' not in finals[0]['label']:raise ValueError('Unexpected first-final index state')
    pdf=folder/'final_qualifying.pdf';text='\n'.join(p.extract_text() for p in PdfReader(pdf).pages)
    rows=final_rows(text)
    if not re.search(r'Document\s+43\b',text):raise ValueError('Wrong native document number')
    entry_text='\n'.join(p.extract_text() for p in PdfReader(folder/'entry_list.pdf').pages)
    entry_rows=parse_entry_rows(entry_text)
    if len(entry_rows)!=22 or set(entry_rows)!=set(name_key(r['name']) for r in rows):
        raise ValueError('Native final and official race-eligible entry list populations differ')
    cache=ROOT/'dist/sara_f1_submission_v7/data/experimental/runtime_cache/jolpica'
    index=json.loads((cache/'index.json').read_text());known={};identity_sources=[]
    for url,records in index.items():
        if '/2026/results.json?' not in url:continue
        eligible=[r for r in records if datetime.fromisoformat(r['retrieved_at']) <= datetime.fromisoformat('2026-12-05T23:59:59.999999+04:00')]
        if not eligible:raise ValueError('No identity-reference capture exists before cutoff')
        record=max(eligible,key=lambda r:r['retrieved_at']);path=cache/record['snapshot_file']
        if sha(path)!=record['sha256']:raise ValueError('API identity-reference source changed')
        identity_sources.append(record)
        for race in json.loads(path.read_text())['MRData']['RaceTable']['Races']:
            for row in race['Results']:
                key=name_key(row['Driver']['givenName']+' '+row['Driver']['familyName'])
                round_number=int(race['round'])
                if key not in known or known[key][0]<round_number:known[key]=(round_number,row)
    aliases={'kimiantonelli':'andreakimiantonelli'}
    team_hints={'mclaren':'mclaren','mercedes':'mercedes','red_bull':'redbull','ferrari':'ferrari',
        'williams':'williams','rb':'racingbulls','aston_martin':'astonmartin','haas':'haas',
        'audi':'audi','cadillac':'cadillac','alpine':'alpine'}
    normalized=[];reconciliation=[]
    for row in rows:
        key=name_key(row['name']);lookup=aliases.get(key,key)
        if lookup not in known:raise ValueError('Unresolved driver identity: '+row['name'])
        number,reference=known[lookup];driver=reference['Driver'];team=reference['Constructor']
        if team_hints[team['constructorId']] not in name_key(entry_rows[key]['team_and_constructor']):
            raise ValueError('Native constructor and historical constructor identity differ: '+row['name'])
        normalized.append(dict(position=str(row['position']),native_name=row['name'],
            Driver={k:driver[k] for k in ['driverId','givenName','familyName']},
            Constructor={k:team[k] for k in ['constructorId','name']},
            identity_source='FIA entry list and qualifying; explicit stable-ID reconciliation'))
        reconciliation.append(dict(native_name=row['name'],qualifying_position=row['position'],
            driver_ref=driver['driverId'],constructor_ref=team['constructorId'],
            latest_historical_round=number,alias_used=key!=lookup,matched_by='name plus native constructor; not car number'))
    def source(name):
        value=json.loads((folder/(name+'.meta.json')).read_text())
        value['local_file']=name+'.pdf';return value
    manifest=dict(source_kind='official_fia_final_qualifying',event=dict(year=2026,round=23),
        classification=source('final_qualifying'),entry_list=source('entry_list'),publication_index=discovery['index'],
        published_at='2026-12-05T19:35:59.999999+01:00',publication_display='05.12.26 19:35 CET',
        publication_precision='Minute; published_at is a conservative minute-end availability bound, not an exact observed second',
        native_document_number=43,native_issue_time_local='2026-12-05T22:33:00+04:00',
        native_issue_time_is_not_publication=True,first_final_reviewed=True,roster_reconciled=True,
        no_revised_final_in_current_index=True,preceding_index_without_final='20261205T183506Z_documents.html',
        qualifying_rows=normalized,identity_reconciliation=reconciliation,identity_reference_sources=identity_sources,
        native_classification_population=22,native_race_eligible_population=22,
        reserve_section_excluded=True,post_qualifying_grid_not_used=True,positions_from_final_not_provisional=True,
        scope='Reviewed official target qualifying input only; historical API extensions remain experimental')
    from datetime import timezone
    validate_manifest(manifest,folder,datetime.now(timezone.utc),datetime.fromisoformat('2026-12-05T23:59:59.999999+04:00'))
    destination.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(manifest=str(destination),native_rows=len(rows),entry_rows=len(entry_rows),
        reconciled_identities=reconciliation,published_at_upper_bound=manifest['published_at'],no_scores_computed=True),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
