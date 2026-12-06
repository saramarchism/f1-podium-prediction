"""Run common input gates once over all 33 remaining 2019–2023 events.

No targets or model scores determine admission. Post-race timing can establish
chronology only, never predictors. This audit preserves all previous freezes.
"""
import importlib.util
import json
import re
from collections import Counter
from datetime import datetime,time,timedelta
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('bulk_helpers',ROOT/'src/33_audit_2025_season.py')
h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
DIR='data/official/batch_2019_2023/'


def pdf_text(path):return '\n'.join(p.extract_text() or '' for p in PdfReader(ROOT/path).pages).replace('\u00a0',' ')


def milliseconds(value):
    clock,_,fraction=value.partition('.')
    if fraction and len(fraction)!=3:raise ValueError('Timing precision not milliseconds')
    return sum(int(p)*1000*60**i for i,p in enumerate(reversed(clock.split(':'))))+int(fraction or '0')


def actual_timing_lower_bound(doc,fetches):
    """Reconstruct a coarse bound from three complete, unpenalised timings.

    First-lap duration = total elapsed - sum(laps 2..N). Subtract it
    from the recorded first crossing clock, allow two seconds for rounding,
    then round DOWN to the hour. No scheduled start is used or exact start
    claimed. Red-flag intervals remain included in the observed lap times.
    """
    files={kind:next((r for r in fetches if r['kind']==kind and r['status']=='downloaded'),None)
           for kind in ['lap_analysis','chronology_result']}
    if not all(files.values()):raise ValueError('Actual timing pair not available')
    for r in files.values():
        if h.sha(r['file'])!=r['sha256']:raise ValueError('Actual timing source changed')
    analysis=pdf_text(files['lap_analysis']['file'])
    result_pdf=PdfReader(ROOT/files['chronology_result']['file'])
    result_text=(result_pdf.pages[-1].extract_text() or '').replace('\u00a0',' ')
    cover=pdf_text(files['chronology_result']['file'])
    if not event_matches(cover,doc):raise ValueError('Wrong final race event')
    normal=h.v2.identity.normalized_name(analysis)
    if h.v2.identity.normalized_name(doc['event']) not in normal or doc['year'] not in analysis or 'Race Lap Analysis' not in analysis:
        raise ValueError('Wrong lap-analysis event/year/session')
    records=h.v2.batch.index_records((ROOT/doc['index_file']).read_text())
    if len([r for r in records if r['path'] and unquote(files['chronology_result']['source_url']).endswith(r['path'])])!=1:
        raise ValueError('Race timing classification not bound to official index')
    rows=re.findall(r'(?m)^(\d+) (\d+) ([^\n]+)\n[ \t]+([^\n]+?) (\d+) (\d+:\d{2}:\d{2}\.\d{3})',result_text)
    selected=[r for r in rows if '*' not in r[2]][:3]
    if len(selected)!=3:raise ValueError('Three independent unstarred finisher timings needed')
    starts=[];evidence=[]
    for pos,car,name,team,laps,elapsed in selected:
        pattern=r'(?m)^'+re.escape(car)+' '+re.escape(name)+r'\s*\nLAP TIME\n(.*?)(?=\n\d{1,2} [A-Za-zÀ-ž]{2,} [A-Za-zÀ-ž]|\nThe F1 FORMULA|\Z)'
        blocks=re.findall(pattern,analysis,re.S)
        if len(blocks)!=1:raise ValueError('Lap timing identity not unique')
        timed=re.findall(r'(?m)^(\d+)[ \t]+(?:P[ \t]+)?(\d+:\d{2}(?::\d{2})?(?:\.\d{3})?)[ \t]*$',blocks[0])
        if [int(n) for n,t in timed]!=list(range(1,int(laps)+1)):raise ValueError('Missing, duplicate or unordered timing laps')
        first=milliseconds(elapsed)-sum(milliseconds(t) for n,t in timed if int(n)>1)
        if not 0<first<600000:raise ValueError('Implausible reconstructed first-lap duration')
        start=milliseconds(timed[0][1])-first
        starts.append(start);evidence.append({'car':car,'driver':name,'complete_laps':int(laps),'elapsed':elapsed,
            'first_crossing_clock':timed[0][1],'reconstructed_first_lap_ms':first,'start_clock_estimate_ms':start})
    if max(starts)-min(starts)>2000:raise ValueError('Independent start reconstructions disagree')
    hour=(min(starts)-2000)//3600000
    if not 0<=hour<24:raise ValueError('Timing day rollover needs separate review')
    lower=datetime.combine(datetime.fromisoformat(doc['race_local_date_candidate']).date(),time(hour),ZoneInfo(doc['circuit_timezone']))
    if datetime.fromisoformat(doc['screen_deadline'])>=lower:raise ValueError('Actual timing bound does not precede the cutoff')
    return {'prestart_witness_file':files['lap_analysis']['file'],'prestart_witness_sha256':files['lap_analysis']['sha256'],
            'chronology_secondary_file':files['chronology_result']['file'],'chronology_secondary_sha256':files['chronology_result']['sha256'],
            'actual_start_lower_bound_local':lower.isoformat(),'chronology_witness_kind':'three_actual_finisher_timing_reconstructions_rounded_down_to_hour',
            'actual_start_exact_known':'0','timing_reconstruction_audit_json':json.dumps(evidence),'timing_used_as_predictor':'0'}


def ordinary_publication_interval(doc,chosen,deadline,fetches):
    """Retain conflicting index/node minutes when both prove the day cutoff.

    This cannot establish a first-final instant for a late/same-day exception.
    It is only an ordinary-cutoff upper bound tied to the exact selected PDF.
    """
    day=datetime.fromisoformat(doc['qualifying_date_candidate']).date()
    if doc.get('same_day_exception_candidate')=='1' or doc['qualifying_date_candidate']==doc['race_local_date_candidate'] or deadline!=datetime.combine(day,time.max,ZoneInfo(doc['circuit_timezone'])):
        raise ValueError('Publication interval is restricted to the ordinary day-end cutoff')
    nodes=[r for r in fetches if r['kind']=='node' and r['status']=='downloaded']
    if len(nodes)!=1:raise ValueError('Unique document-node source needed for publication conflict')
    node=nodes[0]
    if h.sha(node['file'])!=node['sha256']:raise ValueError('Publication node changed')
    text=(ROOT/node['file']).read_text();stamp=re.search(r'<meta property="article:published_time" content="([^"]+)"',text)
    basename=unquote(chosen['path']).split('/')[-1]
    if not stamp or basename not in unquote(text):raise ValueError('Publication node does not bind to selected PDF')
    instant=datetime.fromisoformat(stamp[1])
    if instant.tzinfo is None or instant.astimezone(ZoneInfo(doc['circuit_timezone'])).date().isoformat()!=doc['qualifying_date_candidate']:
        raise ValueError('Node publication not on verified qualifying day')
    bounds=sorted(set(chosen['bounds']+[instant.astimezone(ZoneInfo('UTC'))]))
    if max(bounds)>deadline or max(bounds)-min(bounds)>timedelta(hours=1):raise ValueError('Conflicting metadata cannot prove ordinary cutoff')
    return bounds,{'publication_node_file':node['file'],'publication_node_sha256':node['sha256'],
        'publication_metadata_disagreement_retained':'1','publication_index_utc':min(chosen['bounds']).isoformat(),
        'publication_node_utc':instant.astimezone(ZoneInfo('UTC')).isoformat(),
        'publication_timestamp_basis':'conservative_index_and_exact_pdf_node_interval_not_first_final_instant'}


def event_matches(text,doc):
    aliases={'São Paulo Grand Prix':'Brazilian Grand Prix','Mexico City Grand Prix':'Mexican Grand Prix','70th Anniversary Grand Prix':'70th Anniversary Grand Prix'}
    names={doc['event'],aliases.get(doc['event'],doc['event'])}
    n=h.v2.identity.normalized_name(text)
    if doc['raceId']=='1035':return '70thanniversarygrandprix' in n and 'august2020' in n
    return any(h.v2.identity.normalized_name(doc['year']+name) in n for name in names)


def native_roster(doc,records,fetches,drivers):
    entries=[r for r in records if 'entry list' in r['title'].lower() and r['path']]
    available=[]
    for r in entries:
        if not r['bounds'] or max(r['bounds'])>datetime.fromisoformat(doc['screen_deadline']):continue
        native=next((x for x in fetches if x['kind']=='entry' and x['status']=='downloaded' and unquote(x['source_url']).endswith(r['path'])),None)
        if native:available.append((r,native))
    if not available:return None
    entry,native=max(available,key=lambda pair:max(pair[0]['bounds']))
    later=[r for r in entries if r['bounds'] and max(r['bounds'])<=datetime.fromisoformat(doc['screen_deadline']) and max(r['bounds'])>max(entry['bounds'])]
    if later:raise ValueError('Later entry version not read')
    path=native['file']
    if h.sha(path)!=native['sha256']:raise ValueError('Native entry changed')
    pages=[(p.extract_text() or '').replace('\u00a0',' ') for p in PdfReader(ROOT/path).pages]
    if not all(event_matches(t,doc) for t in pages):raise ValueError('Entry event/year not corroborated')
    for text in pages:
        date=re.search(r'\bDate\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})',text)
        clock=re.search(r'\bTime\s+(\d{1,2}:\d{2})',text)
        issue=datetime.strptime(date[1]+' '+clock[1],'%d %B %Y %H:%M').replace(tzinfo=ZoneInfo(doc['circuit_timezone'])) if date and clock else None
        if not issue or issue>max(entry['bounds']):raise ValueError('Entry printed date/issue conflicts with publication')
    framed='\n'.join(f'L{i}@P1: {line}' for i,line in enumerate(pages[-1].splitlines()))
    rows=h.v2.entry.parse_roster(framed)
    for row in rows:
        row.update(driverId=h.v2.identity.identify_driver(row,[],drivers),raceId=doc['raceId'],
                   publication_utc_latest=max(entry['bounds']).isoformat(),publication_utc_earliest=min(entry['bounds']).isoformat(),
                   source_url=native['source_url'],review_evidence_file=path,review_evidence_sha256=native['sha256'],
                   p1_crossreference_context_verified=int('In addition to the list of cars and drivers' in framed and 'P1' in framed))
    if len({r['driverId'] for r in rows})!=20:raise ValueError('Nonunique native roster')
    return rows


def prestart_witness(doc,fetches):
    if any(r['kind']=='lap_analysis' for r in fetches):return actual_timing_lower_bound(doc,fetches)
    if doc['raceId']=='1113':
        path=DIR+'singapore_2023_prerace_announcement.txt';text=(ROOT/path).read_text()
        source=re.search(r'Source: open\((\{[^\n]+?\})\)',text)
        expected='https://www.formula1.com/en/latest/article/breaking-stroll-to-miss-singapore-grand-prix-following-qualifying-crash.4BlBX210EzxGI4jsr0kPtx'
        claim='On Sunday afternoon, hours before the Grand Prix was set to kick off, Aston Martin released a statement'
        if not source or json.loads(source[1])['ref_id']!=expected or claim not in text or 'will not participate in the Singapore Grand Prix this evening' not in text or 'Sep 17, 2023 7:20am UTC' not in text:
            raise ValueError('Official dated pre-race announcement not established')
        # The report dates the ACTUAL team announcement to Sunday afternoon.
        # Noon is a conservative lower bound on that period, not its exact
        # time and not the race start. The announcement is after the cutoff;
        # its withdrawal is not an input and Stroll remains in the population.
        lower=datetime.fromisoformat('2023-09-17T12:00:00+08:00')
        if doc['race_local_date_candidate']!='2023-09-17' or datetime.fromisoformat(doc['screen_deadline'])>=lower:raise ValueError('Announcement bound insufficient')
        return {'prestart_witness_file':path,'prestart_witness_sha256':h.sha(path),'actual_start_lower_bound_local':lower.isoformat(),
                'chronology_witness_kind':'documented_pre_race_afternoon_team_announcement_period_lower_bound',
                'actual_start_exact_known':'0','announcement_used_as_predictor':'0'}
    failures=[]
    for native in [r for r in fetches if r['kind']=='witness' and r['status']=='downloaded']:
        if h.sha(native['file'])!=native['sha256']:raise ValueError('Chronology witness hash changed')
        indexed=[r for r in h.v2.batch.index_records((ROOT/doc['index_file']).read_text()) if r['title']==native['title'] and r['path'] and unquote(native['source_url']).endswith(r['path'])]
        if len(indexed)!=1:raise ValueError('Chronology witness not bound to event index')
        text=pdf_text(native['file'])
        if not event_matches(text,doc):continue
        issue=h.pub.cover_timestamp(text,doc['circuit_timezone'])
        race_day=datetime.fromisoformat(doc['race_local_date_candidate']).date()
        if not issue or issue.date() not in {race_day,race_day+timedelta(days=1)}:continue
        flat=' '.join(text.split())
        match=re.search(r'(?:parts have|part has|components have) been replaced today after (\d{1,2}:\d{2}) and before the start of the race',flat,re.I)
        kind='actual_prestart_replacement_after_clock'
        if match and re.search(r'Before the [Rr]ace:',text):
            # Race scrutineering can be issued after midnight. The BEFORE RACE
            # section describes the subject race day, not the later issue day.
            # Retain this distinction explicitly; never move the cutoff.
            lower=datetime.combine(race_day,datetime.strptime(match[1],'%H:%M').time(),ZoneInfo(doc['circuit_timezone']))
        else:
            stamp=re.search(r'(?m)^Time\s+(\d{1,2}:\d{2})\s*\nSession\s+([^\n]+)',text)
            if stamp and (stamp[2].strip()=='Reconnaissance Laps' or re.search(r'(?:at the time of the Start Signal|moved prior to the start signal|moved before the start signal)',flat,re.I) and re.search(r'video shows some movement|reviewed video evidence|determined|observed',flat,re.I)):
                lower=datetime.combine(issue.date(),datetime.strptime(stamp[1],'%H:%M').time(),ZoneInfo(doc['circuit_timezone']));kind='observed_reconnaissance_or_start_signal_minute'
            elif 'Before the race:' in text and 'On the grid' in text:
                # Date-only conservative bound is sufficient only when the
                # cutoff is on an earlier local calendar day. No clock invented.
                lower=datetime.combine(race_day,time.min,ZoneInfo(doc['circuit_timezone']));kind='race_day_grid_checks_date_only'
            else:continue
        if datetime.fromisoformat(doc['screen_deadline'])<lower:
            return {'prestart_witness_file':native['file'],'prestart_witness_sha256':native['sha256'],
                    'actual_start_lower_bound_local':lower.isoformat(),'chronology_witness_kind':kind,'actual_start_exact_known':'0',
                    'witness_issue_date_local':issue.date().isoformat(),'witness_subject_race_date_local':race_day.isoformat(),
                    'witness_issued_after_race_day':str(int(issue.date()!=race_day))}
        failures.append(native['title'])
    raise ValueError('Before-start chronology still unproven')


def check_notice(native,doc,records,official):
    if h.sha(native['file'])!=native['sha256']:raise ValueError('Notice changed')
    selected=[r for r in records if r['title']==native['title'] and unquote(native['source_url']).endswith(r['path'])]
    if len(selected)!=1 or not selected[0]['bounds'] or max(selected[0]['bounds'])>datetime.fromisoformat(doc['screen_deadline']):raise ValueError('Notice not available at cutoff')
    text=pdf_text(native['file']);flat=' '.join(text.split())
    if not event_matches(text,doc):raise ValueError('Notice event/year differs')
    issue=h.pub.cover_timestamp(text,doc['circuit_timezone'])
    if not issue or issue>max(selected[0]['bounds']):raise ValueError('Notice issue/publication conflict')
    if re.search(r'Decision No further action\b',flat,re.I):return 'explicit_no_further_action'
    if 'scrutineering' in native['title'].lower() and re.search(r'All the above items were found to be in conformity',flat,re.I):return 'explicit_technical_conformity'
    if 'Pit Lane Speeding' in native['title'] and re.search(r'Decision The competitor .+? is fined [€£$]\s*\d+',flat):return 'monetary_fine_only'
    if native['title']=='Stewards Substitution' and 'nominate Mr. Bruno Correia to replace Mr. Petrov' in flat:return 'administrative_steward_replacement'
    if native['title']=='Race Directors Note - Pre-Race Activities' and 'National Anthem' in text and 'Michael Masi' in text and not re.search(r'penalty|disqualified|lap times deleted',text,re.I):return 'ceremony_procedure_only'
    if native['title']=='Provisional Strarting Grid' and 'Provisional Starting Grid' in text:return 'source_title_typo_starting_grid_only_not_Q_classification'
    if native['title']=='Qualifying Deleted Lap Times':
        deleted=re.findall(r'(?m)^\s*\d+\s+\d+\s+(\d+)\s+[^\n]+?\d{2}:\d{2}:\d{2}\s+(\d:\d{2}\.\d{3}|PIT)\s*$',text)
        if not deleted or 'Deletion of the lap times shown' not in text:raise ValueError('Deleted lap table unreadable')
        classification=pdf_text(doc['local_pdf'])
        for car,duration in deleted:
            if duration=='PIT':continue
            row=next((r for r in official if r['number']==car),None)
            if not row:raise ValueError('Deleted lap driver missing from selected source')
            pattern=r'(?m)^\s*(?:(?:\d{1,2}|DQ|DSQ|NC|N/C)\s+)?'+re.escape(car)+r'\s+[A-Za-zÀ-ž][^\n]*\n[^\n]*(?:\n[^\n]*)?'
            blocks=re.findall(pattern,classification)
            if len(blocks)!=1 or duration in blocks[0]:raise ValueError('Deleted lap may be a selected qualifying best time')
        return 'deleted_laps_not_selected_best_times_or_PIT'
    raise ValueError('Notice requires scoped review: '+native['title'])


def verify_constructor_ids(roster,expected):
    if not roster:return  # The population gate reports missing evidence explicitly.
    prefixes={'9':['Oracle Red Bull Racing','Red Bull Racing','Aston Martin Red Bull Racing'],
              '6':['Scuderia Ferrari','Scuderia Mission Winnow Ferrari'],
              '117':['Aston Martin Aramco','Aston Martin Cognizant'],
              '131':['Mercedes AMG Petronas'],'214':['BWT Alpine F1 Team','Alpine F1 Team'],
              '1':['McLaren F1 Team'],'210':['MoneyGram Haas F1 Team','Haas F1 Team','Uralkali Haas F1 Team','Rich Energy Haas F1 Team'],
              '51':['Alfa Romeo F1 Team','Alfa Romeo Racing'],'213':['Scuderia AlphaTauri'],
              '3':['Williams Racing','ROKiT Williams Racing'],'211':['BWT Racing Point F1 Team','SportPesa Racing Point F1 Team'],
              '4':['Renault F1 Team','Renault DP World F1 Team'],'5':['Red Bull Toro Rosso Honda','Scuderia Toro Rosso']}
    teams={}
    for row in roster:
        text=h.v2.identity.normalized_name(row['constructor_text'])
        found=[key for key,labels in prefixes.items() if any(text.startswith(h.v2.identity.normalized_name(label)) for label in labels)]
        if len(found)!=1:raise ValueError('Official team prefix not mapped uniquely')
        teams[row['driverId']]=found[0]
    if any(teams.get(r['driverId'])!=r['constructorId'] for r in expected):raise ValueError('Constructor identity conflicts with official roster')


def main():
    closed=ROOT/'data/freezes/2019_2025_qualifying_podium_v3.json'
    if closed.exists():
        for path,digest in json.loads(closed.read_text())['source_sha256'].items():
            if h.sha(path)!=digest:raise ValueError('Closed selection changed: '+path)
        print('Closed v3 selection verified; no working evidence overwritten.');return
    baseline=json.loads((ROOT/'data/freezes/2019_2025_input_audit_v2.json').read_text())
    for path,digest in baseline['source_sha256'].items():
        if h.sha(path)!=digest:raise ValueError('Frozen v2 evidence changed')
    cases=h.read('results/batch_2019_2023_cases.csv');old_docs=h.read('results/publication_cutoff_documents.csv')
    rosters=h.read('results/reviewed_entry_list_comparison.csv');universe=h.read('data/derived/qualifying_universe.csv');drivers=h.read('data/raw/drivers.csv')
    races={r['raceId']:r for r in h.read('data/raw/races.csv')};circuits={r['circuitId']:r for r in h.read('data/raw/circuits.csv')}
    day_checks={r['raceId']:r for r in json.loads((ROOT/'data/official_source_checks.json').read_text())}
    fetches=json.loads((ROOT/(DIR+'fetch_manifest.json')).read_text())['records']
    old_sources=h.v2.quality.official_evidence_rows()
    manual_path=DIR+'visual_transcriptions.json'
    manual={r['raceId']:r for r in json.loads((ROOT/manual_path).read_text())['records']} if (ROOT/manual_path).exists() else {}
    template=old_docs[0];checks=[];output=[];proofs=[];entry_rows=[];source_rows=[];notice_rows=[];sources={}
    policy_path='data/cutoff_policy_2026_12_01.json';sources[policy_path]=h.sha(policy_path)
    for case in cases:
        rid=case['raceId'];race=races[rid];errors=[];doc=None
        roster=[];official=[];expected=[]
        try:
            ds=[d for d in old_docs if d['raceId']==rid];index_path=case['index_file']
            if not index_path:raise ValueError('Official event index missing')
            records=h.v2.batch.index_records((ROOT/index_path).read_text())
            finals=[r for r in records if re.search(r'final qualifying class(?:i)?f(?:i)?cation',r['title'],re.I) and not re.search('sprint|shootout|recalled',r['title'],re.I)]
            if not finals or any(not r['bounds'] for r in finals):raise ValueError('Final versions/publication missing')
            zone=h.v2.identity.ZONES[circuits[race['circuitId']]['circuitRef']]
            doc={**template,**(ds[0] if ds else {}),'raceId':rid,'year':race['year'],'event':race['name'],'index_file':index_path,'circuit_timezone':zone}
            if not ds:doc.update(qualifying_date_candidate='',qualifying_date_basis='unknown',local_pdf='',source_sha256='')
            day=day_checks.get(rid,{}).get('actual_qualifying_date','')
            if day:doc.update(qualifying_date_candidate=day,qualifying_date_basis='official_schedule_check')
            report=DIR+'day_'+rid+'.txt'
            if (ROOT/report).exists():
                text=(ROOT/report).read_text();stamp=re.search(r'L\d+: ([A-Za-z]{3} \d{1,2}, \d{4} \d{1,2}:\d{2}[ap]m) UTC',text)
                if not stamp:raise ValueError('Session report publication date missing')
                day=datetime.strptime(stamp[1],'%b %d, %Y %I:%M%p').replace(tzinfo=ZoneInfo('UTC')).astimezone(ZoneInfo(zone)).date().isoformat()
                doc.update(qualifying_date_candidate=day,blockers='');doc=h.v2.completed_session_day(report,doc)
            else:day=doc.get('qualifying_date_candidate','')
            if not day:raise ValueError('Actual qualifying day unverified')
            deadline=datetime.combine(datetime.fromisoformat(day).date(),time.max,ZoneInfo(zone))
            if not ds:
                doc['race_local_date_candidate']=datetime.fromisoformat(race['date']+'T'+race['time']+'+00:00').astimezone(ZoneInfo(zone)).date().isoformat()
            same_day=day==doc['race_local_date_candidate']
            eligible=[r for r in finals if max(r['bounds'])<=deadline]
            special=same_day or not eligible
            chosen=min(finals,key=lambda r:min(r['bounds'])) if special else max(eligible,key=lambda r:max(r['bounds']))
            if not special and rid=='1061':
                interval,metadata=ordinary_publication_interval(doc,chosen,deadline,[r for r in fetches if r['raceId']==rid])
                chosen={**chosen,'bounds':interval};doc.update(metadata)
            if special:
                if len(chosen['bounds'])!=1:raise ValueError('First-final exact publication still ambiguous')
                blocks=[b for b in re.findall(r'<li class="document-row\b.*?</li>',(ROOT/index_path).read_text(),re.S) if chosen['path'] in unquote(b)]
                epoch=re.search(r'<li class="document-row\s+key-(\d{10})\b',blocks[0]) if len(blocks)==1 else None
                if not epoch or datetime.fromtimestamp(int(epoch[1]),ZoneInfo('UTC'))!=chosen['bounds'][0]:raise ValueError('Exact first-final instant lacks corroborated epoch metadata')
                if len([r for r in finals if min(r['bounds'])<=max(chosen['bounds'])])!=1:raise ValueError('First final not uniquely established')
                deadline=chosen['bounds'][0]
            doc.update(source_url='https://www.fia.com'+chosen['path'],publication_display=chosen['display'],publication_label=chosen['label'],
                       publication_utc_earliest_interpretation=min(chosen['bounds']).isoformat(),publication_utc_latest_interpretation=max(chosen['bounds']).isoformat(),
                       screen_deadline=deadline.astimezone(ZoneInfo(zone)).isoformat(),same_day_exception_candidate=str(int(same_day)),
                       publication_cutoff_screen=h.pub.screen(chosen['bounds'],deadline),blockers='')
            native=next((r for r in ds if unquote(r['source_url']).endswith(chosen['path']) and r['local_pdf'] and (ROOT/r['local_pdf']).is_file()),None)
            downloaded=next((r for r in fetches if r['status']=='downloaded' and r['kind']=='qualifying' and unquote(r['source_url']).endswith(chosen['path'])),None)
            if downloaded:doc.update(local_pdf=downloaded['file'],source_sha256=downloaded['sha256'])
            elif native:doc.update(local_pdf=native['local_pdf'],source_sha256=native['source_sha256'])
            else:raise ValueError('Selected native final not downloaded')
            cover=PdfReader(ROOT/doc['local_pdf']).pages[0].extract_text() or '';issue=h.pub.cover_timestamp(cover,zone)
            if not issue or issue>max(chosen['bounds']):raise ValueError('Final cover issue/publication conflict')
            if special:
                doc.update(prestart_witness(doc,[r for r in fetches if r['raceId']==rid]))
                doc.update(first_final_before_actual_start_verified='1',screen_deadline_basis='approved_same_day_first_final' if same_day else 'approved_late_first_final')
            roster=native_roster(doc,records,[r for r in fetches if r['raceId']==rid],drivers)
            if roster is None:roster=[dict(r) for r in rosters if r['raceId']==rid]
            official=[dict(r) for r in old_sources if r['raceId']==rid and r['source_pdf']==doc['local_pdf']]
            if rid in manual:
                if manual[rid]['source_file']!=doc['local_pdf']:raise ValueError('Visual transcription source differs from selected version')
                official=h.v2.recovery.checked_rows(manual[rid],roster,drivers);sources[manual_path]=h.sha(manual_path)
            elif not official:official=h.v2.native_classification(doc,roster,drivers)
            expected=[dict(r) for r in universe if r['raceId']==rid];by_driver={r['driverId']:r for r in official}
            for row in expected:
                if row['driverId'] in by_driver:
                    for key in ['position','number','qualifying_status']:row[key]=str(by_driver[row['driverId']].get(key) or ('classified' if key=='qualifying_status' else ''))
            verify_constructor_ids(roster,expected)
            verify_doc={**doc,'same_day_exception_candidate':'0'} if special else doc
            errors.extend(h.v2.quality.verify_input_review({'selected_classification_file':doc['local_pdf'],'other_decisions_reviewed':True},[verify_doc],roster,expected,official))
            notice_errors=h.v2.batch.later_notice_errors(records,doc)
            for error in notice_errors:
                title=error.split(': ',1)[1] if ': ' in error else ''
                native=next((r for r in fetches if r['raceId']==rid and r['kind']=='notice' and r.get('title')==title and r['status']=='downloaded'),None)
                try:
                    if not native:raise ValueError('Notice not cached: '+title)
                    conclusion=check_notice(native,doc,records,official)
                    notice_rows.append({'raceId':rid,'title':title,'conclusion':conclusion,'source_file':native['file'],'source_sha256':native['sha256']})
                    sources[native['file']]=native['sha256']
                except ValueError as exc:errors.append(str(exc))
            if not errors:
                proofs.append(doc);entry_rows.extend(roster);source_rows.extend(official)
                for path in [doc['local_pdf'],doc['index_file'],doc.get('publication_node_file'),doc.get('prestart_witness_file'),doc.get('chronology_secondary_file'),doc.get('session_day_evidence_file'),*(r.get('review_evidence_file') for r in roster)]:
                    if path and (ROOT/path).is_file():sources[path]=h.sha(path)
                for row in expected:
                    output.append({'raceId':rid,'year':race['year'],'split':h.v2.quality.split(race['year']),'driverId':row['driverId'],'constructorId':row['constructorId'],
                        'circuitId':race['circuitId'],'qualifying_position':row['position'],'qualifying_position_missing':int(not row['position']),
                        'qualifying_status':row['qualifying_status'],'qualifying_day_local':day,'cutoff_local':doc['screen_deadline'],
                        'classification_file':doc['local_pdf'],'classification_source_url':doc['source_url'],'classification_sha256':doc['source_sha256'],
                        'population_update_source_url':'','input_audit_passed':1,'final_model_eligible':0})
        except (ValueError,KeyError,StopIteration,FileNotFoundError) as exc:errors.append(str(exc) or type(exc).__name__)
        checks.append({'raceId':rid,'year':race['year'],'event':race['name'],'input_recovered':int(not errors),'reasons':';'.join(dict.fromkeys(errors)),
                       'roster_rows':len(roster),'official_rows':len(official),'canonical_rows':len(expected),'admitted_rows':len(expected) if not errors else 0})
        print(f"{rid}: roster={len(roster)}, official={len(official)}, canonical={len(expected)} -> admitted={len(expected) if not errors else 0}; {'passed' if not errors else ';'.join(dict.fromkeys(errors))}")
    for name,rows in [('checks',checks),('additional_inputs',output),('publication_documents',proofs),('entry_rosters',entry_rows),('classification_evidence',source_rows),('notice_reviews',notice_rows)]:
        path=DIR+name+'.csv';h.write(path,rows)
        if rows:sources[path]=h.sha(path)
    recovered=sum(r['input_recovered'] for r in checks)
    summary={'cases_reviewed':len(checks),'new_input_events_recovered':recovered,'remaining_events':len(checks)-recovered,
             'new_input_rows':len(output),'input_recovered_by_year':dict(Counter(r['year'] for r in checks if r['input_recovered'])),
             'checks':checks,'source_sha256':sources,'target_checks_complete':False,'previous_versions_preserved':True,
             'model_performance_evaluated':False,'full_model_dataset_ready':False}
    (ROOT/'results/batch_2019_2023_input_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='source_sha256'},indent=2))


if __name__=='__main__':main()
