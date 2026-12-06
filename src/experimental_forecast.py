"""Isolated upcoming-race experiment. API rows never become certified core rows."""
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime,time,timedelta,timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from experimental_feed import JolpicaFeed,FeedError
from momentum import RaceResult,build_momentum
from momentum_model import features
from podium_model import top_three
from verified_momentum import ROOT,read_csv,sha

# Circuit-local zones explicitly supported by this limited experiment. Unknown
# or new venues require a reviewed zone mapping, never a guessed UTC deadline.
ZONES={'albert_park':'Australia/Melbourne','shanghai':'Asia/Shanghai','suzuka':'Asia/Tokyo',
    'bahrain':'Asia/Bahrain','jeddah':'Asia/Riyadh','miami':'America/New_York','imola':'Europe/Rome',
    'monaco':'Europe/Monaco','catalunya':'Europe/Madrid','villeneuve':'America/Toronto',
    'red_bull_ring':'Europe/Vienna','silverstone':'Europe/London','spa':'Europe/Brussels',
    'hungaroring':'Europe/Budapest','zandvoort':'Europe/Amsterdam','monza':'Europe/Rome',
    'baku':'Asia/Baku','marina_bay':'Asia/Singapore','americas':'America/Chicago',
    'rodriguez':'America/Mexico_City','interlagos':'America/Sao_Paulo','vegas':'America/Los_Angeles',
    'losail':'Asia/Qatar','yas_marina':'Asia/Dubai'}


def instant(day,clock):
    if not day or not clock:raise FeedError('The feed does not provide an exact scheduled session time.')
    value=datetime.fromisoformat(day+'T'+clock.replace('Z','+00:00'))
    if value.tzinfo is None:raise FeedError('Timezone-aware session times are required.')
    return value


@dataclass(frozen=True)
class ExperimentalVersion:
    race_id:str
    published_at:datetime  # API observation, NOT a claimed FIA publication.
    version_id:str
    source_sha256:str
    rows:tuple

    def validate(self):
        # Structural admission only. Deliberately no certified=True attribute:
        # the historical engine can use this protocol without relabelling data.
        if self.published_at.tzinfo is None:raise FeedError('API observation time has no timezone.')
        if len({r.driver_id for r in self.rows})!=len(self.rows):raise FeedError('Duplicate API result entrant.')
        ranks=sorted(r.position for r in self.rows if r.position is not None)
        if len(ranks)<3 or ranks!=list(range(1,len(ranks)+1)):
            raise FeedError('API classified ranks are incomplete or not contiguous; no inferred repair is allowed.')
        if any((r.status=='classified')!=(r.position is not None) for r in self.rows):
            raise FeedError('API rank/status conflict.')


class ExperimentalForecast:
    def __init__(self,verified_agent,feed=None,clock=None,log_dir=None):
        self.verified=verified_agent
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.feed=feed or JolpicaFeed(clock=self.clock)
        self.log_dir=Path(log_dir) if log_dir else ROOT/'results/experimental_forecasts'
        self.driver_refs={r['driverRef']:r['driverId'] for r in read_csv('data/raw/drivers.csv')}
        self.team_refs={r['constructorRef']:r['constructorId'] for r in read_csv('data/raw/constructors.csv')}

    def _identity(self,entry):
        driver=entry['Driver'];team=entry['Constructor'];ref=driver['driverId'];tid=team['constructorId']
        # An unknown source ID gets a stable namespace, never a car-number match.
        did=self.driver_refs.get(ref,str(10**12+int(hashlib.sha256(ref.encode()).hexdigest()[:10],16)))
        return did,self.team_refs.get(tid,'api:'+tid),driver['givenName']+' '+driver['familyName'],team['name']

    def races(self):
        now=self.clock();result=[];sources=[]
        for year in [now.year,now.year+1]:
            races,records=self.feed.table(year);sources+=records
            for race in races:
                start=instant(race.get('date'),race.get('time'))
                if start>now:
                    result.append(dict(year=int(race['season']),round=int(race['round']),name=race['raceName'],
                        scheduled_start=start.isoformat(),qualifying_scheduled=race.get('Qualifying'),
                        source_quality='Public API; not FIA-audited'))
            if result:break
        return dict(section='experimental',races=result,sources=sources,
            notice='Experimental — future-race performance not yet validated. API data have not received the core dataset’s FIA audit.')

    def _version(self,race,sources,rid):
        rows=[]
        entries=race.get('Results',[])
        winners=[r for r in entries if str(r.get('position'))=='1']
        if len(winners)!=1 or int(winners[0].get('laps',0))<1:raise FeedError('API winner/lap coverage is unavailable.')
        minimum_laps=int(winners[0]['laps'])*9//10
        for entry in entries:
            did,tid,_,_=self._identity(entry);text=str(entry.get('positionText',''));status=str(entry.get('status','')).lower()
            laps=int(entry.get('laps',-1))
            if laps<0:raise FeedError('API historical lap coverage is unavailable.')
            if status in {'disqualified','excluded'} or text=='D':position=None;state='disqualified'
            elif status in {'did not start','withdrew','did not qualify'} or text in {'W','F'}:position=None;state='did_not_start'
            elif laps<minimum_laps:position=None;state='not_classified'
            elif text.isdigit() and int(text)>0:position=int(text);state='classified'
            elif text in {'R','N'}:position=None;state='not_classified'
            else:raise FeedError('Unrecognised API result status; no finishing rank was invented.')
            rows.append(RaceResult(did,tid,position,state))
        if len(rows)<15:raise FeedError('API historical result population appears incomplete.')
        digest=hashlib.sha256(json.dumps(race,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        observed=max(datetime.fromisoformat(s['retrieved_at']) for s in sources)
        version=ExperimentalVersion(rid,observed,'experimental-api:'+rid+':'+digest[:12],digest,tuple(rows))
        version.validate();return version

    def prepare(self,year,round_number):
        now=self.clock();year=int(year);round_number=int(round_number)
        if not 2026<=year<=now.year+1:raise FeedError('This experiment supports upcoming seasons from 2026 onwards only.')
        self.verified._verify_runtime()
        schedule,sources=self.feed.table(year)
        selected=[r for r in schedule if int(r['round'])==round_number]
        if len(selected)!=1:raise FeedError('Select an upcoming race from the experimental calendar.')
        event=selected[0];start=instant(event.get('date'),event.get('time'))
        if now>=start:raise FeedError('The scheduled race start has passed; prospective forecasting is closed.')
        q=event.get('Qualifying',{});q_start=instant(q.get('date'),q.get('time'))
        zone=ZONES.get(event['Circuit']['circuitId'])
        if not zone:raise FeedError('Circuit timezone not reviewed for this experiment.')
        local_q=q_start.astimezone(ZoneInfo(zone));local_start=start.astimezone(ZoneInfo(zone))
        if local_q.date()==local_start.date():
            raise FeedError('Same-day qualifying/race needs an official first-final cutoff review; this API-only path is blocked.')
        cutoff=datetime.combine(local_q.date(),time.max,ZoneInfo(zone))
        # A current calendar can be inspected for readiness, but the forecast
        # record must use a calendar snapshot acquired before the deadline too.
        prior_schedule,sources=self.feed.table(year,asof=cutoff)
        prior_event=[r for r in prior_schedule if int(r['round'])==round_number]
        if len(prior_event)!=1:raise FeedError('No pre-deadline calendar record is available for this race.')
        old=prior_event[0]
        if any(old.get(k)!=event.get(k) for k in ['date','time','Qualifying']) or old['Circuit']['circuitId']!=event['Circuit']['circuitId']:
            raise FeedError('The event schedule changed after the captured cutoff; manual review is required.')
        event=old
        asof=min(now,cutoff)
        checks=[]
        def check(name,passed,detail):checks.append(dict(name=name,passed=bool(passed),detail=detail))
        check('Qualifying session window',now>=q_start+timedelta(hours=2),
            'A conservative two-hour buffer after scheduled qualifying is used; it does not certify a final FIA classification.')
        # Snapshot timestamps are availability evidence now, not a reconstruction
        # of first FIA-final publication. No post-deadline snapshot may predict.
        qualifying,q_sources=self.feed.table(year,'qualifying',round_number,asof=cutoff)
        sources+=q_sources
        q_rows=qualifying[0].get('QualifyingResults',[]) if qualifying else []
        check('Qualifying data',len(q_rows)>=15,'At least 15 distinct qualifying entrants are required; API roster completeness is not independently FIA-verified.')
        calendar=dict(self.verified.calendar);versions=list(self.verified.versions)
        history_used=[];unknown_history=[]
        # The verified store intentionally ends before the last 2025 GP. Fill
        # that single gap from API, rather than silently skipping the test GP.
        missing=[rid for rid in calendar if rid not in {v.race_id for v in versions}]
        for rid in missing:
            season,number=calendar[rid]
            races,records=self.feed.table(season,'results',number,asof=cutoff);sources+=records
            if len(races)!=1:unknown_history.append(f'{season} round {number}')
            else:versions.append(self._version(races[0],records,rid));history_used.append(dict(year=season,round=number,source='public_api'))
        for season in range(2026,year+1):
            season_schedule,records=self.feed.table(season,asof=cutoff);sources+=records
            rounds=sorted(int(r['round']) for r in season_schedule)
            if not rounds or rounds!=list(range(1,max(rounds)+1)):
                unknown_history.append(f'{season} schedule incomplete')
            results,result_sources=self.feed.table(season,'results',asof=cutoff);sources+=result_sources
            by_round={int(r['round']):r for r in results}
            for race in season_schedule:
                number=int(race['round']);key=(season,number);rid=f'exp_{season}_{number}'
                calendar[rid]=key
                if key>=(year,round_number):continue
                if instant(race.get('date'),race.get('time'))>=now:unknown_history.append(f'{season} round {number} not completed');continue
                if number not in by_round:unknown_history.append(f'{season} round {number}');continue
                versions.append(self._version(by_round[number],result_sources,rid))
                history_used.append(dict(year=season,round=number,source='public_api'))
            if season==year and round_number in by_round:raise FeedError('API already contains the target race outcome; forecast rejected.')
        check('Complete intervening race history',not unknown_history,
            'All preceding scheduled GP must have results. Missing: '+(', '.join(unknown_history) if unknown_history else 'none'))
        asof=min(self.clock(),cutoff)
        if any(datetime.fromisoformat(s['retrieved_at'])>asof for s in sources):
            raise FeedError('A source snapshot is later than the forecast time or qualifying-day deadline.')
        same_season=[len(v.rows) for v in versions if calendar[v.race_id][0]==year]
        expected_entrants=max(same_season) if same_season else 20
        checks[1]['passed']=len(q_rows)>=expected_entrants
        checks[1]['detail']=f'At least {expected_entrants} distinct qualifying entrants are required, based on the observed season population (or a 20-driver fallback). This is not an independent FIA roster check.'
        inputs=[];names={};identities={};ranks=[];rid=f'exp_{year}_{round_number}'
        calendar[rid]=(year,round_number)
        for entry in q_rows:
            did,tid,name,team=self._identity(entry)
            if did in names:raise FeedError('Duplicate or colliding driver identity in API qualifying.')
            names[did]=(name,team);identities[did]=dict(driver_ref=entry['Driver']['driverId'],constructor_ref=entry['Constructor']['constructorId'])
            raw=entry.get('position');position=int(raw) if raw not in {None,''} else None
            if position is not None:
                if not 1<=position<=30:raise FeedError('API qualifying position is invalid.')
                ranks.append(position)
            inputs.append(dict(raceId=rid,driverId=did,constructorId=tid,qualifying_position=position,
                qualifying_position_missing=int(position is None),cutoff_local=asof.isoformat()))
        if len(ranks)!=len(set(ranks)):raise FeedError('Duplicate API qualifying rank.')
        sources=list({(s['source_url'],s['retrieved_at'],s['sha256']):s for s in sources}.values())
        return dict(event=event,year=year,round=round_number,start=start,cutoff=cutoff,asof=asof,
            inputs=inputs,names=names,identities=identities,calendar=calendar,versions=versions,sources=sources,
            checks=checks,ready=all(c['passed'] for c in checks),history_used=history_used)

    def status(self,year,round_number):
        state=self.prepare(year,round_number)
        return dict(section='experimental',ready=state['ready'],race=dict(year=state['year'],round=state['round'],name=state['event']['raceName']),
            scheduled_start=state['start'].isoformat(),qualifying_day_deadline=state['cutoff'].isoformat(),
            asof=state['asof'].isoformat(),checks=state['checks'],sources=state['sources'],
            verified_prior_gp=len(self.verified.versions),experimental_prior_gp=len(state['history_used']),
            historical_test_results_reused=True,core_audit_equivalent=False,fia_first_final_publication_verified=False,
            experimental_classification_rule='API explicit ranks/status plus rounded-down 90% winner-lap coverage. No printed FIA classification audit.',
            notice='Experimental — not validated on future races. New API data are not subjected to the core FIA audit.')

    def predict(self,year,round_number):
        state=self.prepare(year,round_number)
        if not state['ready']:raise FeedError('Forecast unavailable: '+ '; '.join(c['name'] for c in state['checks'] if not c['passed']))
        momentum=build_momentum(state['inputs'],state['calendar'],state['versions'])
        if len(momentum)!=len(state['inputs']):raise FeedError('Experimental feature build dropped entrants.')
        frame=pd.DataFrame([{**r,**m} for r,m in zip(state['inputs'],momentum)])
        with threadpool_limits(limits=1):scores=self.verified.model.predict_proba(features(frame,'qualifying_driver_team'))[:,1]
        score_frame=frame[['raceId','driverId']].assign(probability=scores);picks=top_three(score_frame)
        entrants=[]
        for index,row in frame.iterrows():
            name,team=state['names'][row['driverId']]
            entrants.append(dict(driver_id=row['driverId'],driver=name,team=team,probability=float(scores[index]),
                selected=bool(picks.iloc[index]),qualifying_position=None if pd.isna(row['qualifying_position']) else int(row['qualifying_position']),
                driver_history_count=int(row['driver_history_count']),team_history_gp_count=int(row['team_history_gp_count']),
                driver_recent_podium_rate=None if pd.isna(row['driver_recent_podium_rate']) else float(row['driver_recent_podium_rate']),
                team_recent_podium_rate=None if pd.isna(row['team_recent_podium_rate']) else float(row['team_recent_podium_rate']),
                numeric_features={key:None if pd.isna(row[key]) else float(row[key]) for key in self.verified.model_manifest['features']},
                history_version_ids=row['history_version_ids'].split('|'),history_race_ids=row['history_raceIds'].split('|'),
                source_identity=state['identities'][row['driverId']]))
        entrants.sort(key=lambda r:(-r['probability'],int(r['driver_id'])))
        run_id=uuid4().hex;created=self.clock()
        if created>=state['start']:raise FeedError('Race start window passed during inference; forecast not issued.')
        result=dict(section='experimental',agent_version='podium_agent_v3_experimental',run_id=run_id,
            created_at=created.isoformat(),asof=state['asof'].isoformat(),race=dict(year=state['year'],round=state['round'],name=state['event']['raceName']),
            scheduled_start=state['start'].isoformat(),qualifying_day_deadline=state['cutoff'].isoformat(),
            model_version='final_model_v2',model_sha256=sha(self.verified.model_manifest['model_artifact']),model_retrained=False,
            core_audit_equivalent=False,fia_first_final_publication_verified=False,
            entrants=entrants,sources=state['sources'],checks=state['checks'],
            verified_prior_gp=len(self.verified.versions),experimental_history=state['history_used'],
            warnings=['Experimental — future-race performance not yet validated.',
                'New Jolpica API inputs have not received the FIA source/version audit applied to the core dataset.',
                'The API qualifying roster, status semantics and scheduled qualifying day may differ from official final FIA sources.',
                'Experimental result normalisation excludes drivers below rounded-down 90% winner-lap coverage; this is not a printed FIA classification check.',
                'Only snapshots captured before the displayed deadline and inference time are used; first-final FIA publication is not independently certified.',
                'Historical test-period results can supply later momentum, but the model is fixed and no historical test result is revised.',
                'Podium membership, not finishing order. No weather or strategy inputs. Scheduled start is not a verified live start signal.'])
        self.log_dir.mkdir(parents=True,exist_ok=True)
        result['audit_log']=str((self.log_dir/(run_id+'.json')).relative_to(ROOT)) if self.log_dir.is_relative_to(ROOT) else str(self.log_dir/(run_id+'.json'))
        with (self.log_dir/(run_id+'.json')).open('x') as stream:json.dump(result,stream,indent=2,ensure_ascii=False,allow_nan=False)
        return result
