"""Deterministic prediction workflow: validate, rebuild as-of inputs, infer, explain.

No LLM, online search, training, outcome scoring or weather/strategy inference.
Only historical GP after the fixed model's fitting period are replayable.
"""
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from momentum import build_momentum
from momentum_model import features, DRIVER, TEAM
from podium_model import features as reference_features, top_three
from verified_momentum import (ROOT, HISTORY_FREEZE, INPUT_FREEZE, load_verified,
    read_csv, sha, verify_freeze)

MODEL_FREEZE='data/freezes/2019_2025_final_model_v2.json'
FEATURE_FREEZE='data/freezes/2019_2025_momentum_features_v1.json'


class PodiumAgent:
    def __init__(self, log_dir=None):
        self.log_dir=Path(log_dir) if log_dir is not None else ROOT/'results/agent_runs_en'
        self.model_manifest=verify_freeze(MODEL_FREEZE)
        self.feature_manifest=verify_freeze(FEATURE_FREEZE)
        self.inputs,self.calendar,self.versions=load_verified()
        self.cached={(r['raceId'],r['driverId']):r for r in read_csv(self.feature_manifest['feature_csv'])}
        self.races={r['raceId']:r for r in read_csv('data/raw/races.csv')}
        self.drivers={r['driverId']:r['forename']+' '+r['surname'] for r in read_csv('data/raw/drivers.csv')}
        self.teams={r['constructorId']:r['name'] for r in read_csv('data/raw/constructors.csv')}
        self.model=joblib.load(ROOT/self.model_manifest['model_artifact'])
        self.reference=joblib.load(ROOT/self.model_manifest['reference_artifact'])
        self.fit_end=max(datetime.fromisoformat(r['cutoff_local']) for r in self.inputs if r['split'] in {'train','validation'})
        self.available={r['raceId'] for r in self.inputs if r['split']=='test' and datetime.fromisoformat(r['cutoff_local'])>self.fit_end}

    def list_races(self):
        return [dict(race_id=rid,year=self.calendar[rid][0],round=self.calendar[rid][1],
                     name=self.races[rid]['name']) for rid in sorted(self.available,key=self.calendar.get)]

    def _verify_runtime(self):
        # Also catches evidence changed after a long-running server started.
        for manifest in [self.model_manifest,self.feature_manifest]:
            for file,digest in manifest['source_sha256'].items():
                if sha(file)!=digest:raise ValueError('Frozen file changed: '+file)
        for manifest in [HISTORY_FREEZE,INPUT_FREEZE]:verify_freeze(manifest)

    def predict(self,race_id,write_log=True,mode='api'):
        rid=str(race_id)
        if not rid.isascii() or not rid.isdigit():raise ValueError('Choose a numeric raceId from the available race list.')
        if rid not in self.available:
            raise ValueError('Race unavailable: this demo only accepts verified 2024–2025 races after the training period.')
        self._verify_runtime()
        inputs=[r.copy() for r in self.inputs if r['raceId']==rid]
        cutoff=datetime.fromisoformat(inputs[0]['cutoff_local'])
        if cutoff<=self.fit_end:raise ValueError('The model was trained using information later than this race.')
        if len(inputs)<3 or len({r['driverId'] for r in inputs})!=len(inputs):
            raise ValueError('The race entrant population is incomplete or contains duplicates.')
        # Strict engine rejects missing earlier GP; no current-race outcome.
        momentum=build_momentum(inputs,self.calendar,self.versions)
        if len(momentum)!=len(inputs):raise ValueError('Feature reconstruction dropped entrants.')
        rows=[{**r,**m} for r,m in zip(inputs,momentum)]
        columns=self.model_manifest['features']
        frame=pd.DataFrame(rows)
        frame[columns]=frame[columns].replace('',np.nan).apply(pd.to_numeric,errors='raise')
        for row in rows:
            cached=self.cached[rid,row['driverId']]
            for col in columns:
                actual=row[col];expected=cached[col]
                if actual in {'',None} and expected=='':continue
                if actual in {'',None} or expected=='' or abs(float(actual)-float(expected))>1e-12:
                    raise ValueError('Rebuilt features differ from the verified dataset: '+col)
        x=features(frame,'qualifying_driver_team')
        with threadpool_limits(limits=1):
            probability=self.model.predict_proba(x)[:,1]
            reference_probability=self.reference.predict_proba(reference_features(frame))[:,1]
            transform=self.model.named_steps['scale'].transform(self.model.named_steps['impute'].transform(x))
            contributions=transform*self.model.named_steps['model'].coef_[0]
            intercept=float(self.model.named_steps['model'].intercept_[0])
            logits=self.model.decision_function(x)
        if not np.allclose(contributions.sum(axis=1)+intercept,logits,rtol=0,atol=1e-10):
            raise ValueError('The explanation does not reconstruct the model score.')
        scored=frame[['raceId','driverId']].assign(probability=probability)
        picks=top_three(scored)
        reference_picks=top_three(scored.assign(probability=reference_probability))
        groups={'qualifying':[c for c in columns if c not in DRIVER+TEAM], 'driver_form':DRIVER,'team_form':TEAM}
        entrants=[]
        for index,row in enumerate(rows):
            did,tid=row['driverId'],row['constructorId']
            if did not in self.drivers or tid not in self.teams:raise ValueError('Driver or constructor identity is unavailable.')
            q=row['qualifying_position']
            entrants.append(dict(driver_id=did,driver=self.drivers[did],team_id=tid,team=self.teams[tid],
                probability=float(probability[index]),selected=bool(picks.iloc[index]),
                qualifying_reference_probability=float(reference_probability[index]),
                qualifying_reference_selected=bool(reference_picks.iloc[index]),
                qualifying_position=int(q) if q else None,
                driver_history_count=row['driver_history_count'],
                driver_recent_podium_rate=row['driver_recent_podium_rate'],
                team_history_gp_count=row['team_history_gp_count'],
                team_season_gp_count=row['team_season_gp_count'],
                team_recent_podium_rate=row['team_recent_podium_rate'],
                team_season_podium_rate=row['team_season_podium_rate'],
                numeric_features={c:None if pd.isna(x.iloc[index][c]) else float(x.iloc[index][c]) for c in columns},
                score_explanation=dict(intercept=intercept,log_odds=float(logits[index]),
                    grouped_log_odds={g:float(sum(contributions[index,columns.index(c)] for c in cols)) for g,cols in groups.items()},
                    per_feature_log_odds={c:float(contributions[index,i]) for i,c in enumerate(columns)}),
                history=dict(race_ids=row['history_raceIds'].split('|') if row['history_raceIds'] else [],
                    version_ids=row['history_version_ids'].split('|') if row['history_version_ids'] else [],
                    latest_publication=row['history_latest_publication'].isoformat() if row['history_latest_publication'] else None),
                qualifying_source_url=row['classification_source_url'],qualifying_source_sha256=row['classification_sha256']))
        entrants.sort(key=lambda r:(-r['probability'],int(r['driver_id'])))
        warnings=[
            'Historical replay with the fixed final model: no retraining or race-outcome evaluation.',
            'The three names represent podium membership, not finishing order. Probabilities are individual and need not sum to 100% or 300%.',
            'Recent form describes previous results; score contributions do not establish causal effects.',
            'Weather and strategy are not model inputs. No live forecasts or 2026 races are included.',
            'The documented historical-source limitations remain: four corroborated provisional tables and one dated FIA report.']
        if any(r['team_history_gp_count']==0 for r in entrants):warnings.append('Season start: team history resets to zero; missing values are handled by the already fitted preprocessor.')
        if any(r['driver_history_count']==0 for r in entrants):warnings.append('Some drivers have no prior observations in the available period: the model uses its fixed missing-value treatment.')
        result=dict(agent_version='podium_agent_v2_en',workflow_type='deterministic_prediction_workflow',run_id=uuid4().hex,
            generated_at=datetime.now(timezone.utc).isoformat(),mode=mode,
            race=dict(race_id=rid,year=self.calendar[rid][0],round=self.calendar[rid][1],name=self.races[rid]['name'],cutoff=cutoff.isoformat()),
            model=dict(version='final_model_v2',configuration=self.model_manifest['selected_configuration'],
                fit_years='2019–2023',model_sha256=sha(self.model_manifest['model_artifact']),model_freeze=MODEL_FREEZE),
            top_three=[r['driver_id'] for r in entrants if r['selected']],entrants=entrants,warnings=warnings,
            trace=[dict(step='verify_sources',status='passed'),
                   dict(step='select_race',input_rows=len(self.inputs),output_rows=len(inputs),reason='one requested GP; no entrant drop'),
                   dict(step='rebuild_asof_momentum',input_rows=len(inputs),output_rows=len(rows),status='passed'),
                   dict(step='compare_frozen_features',status='passed'),dict(step='predict_fixed_model',status='passed'),
                   dict(step='explain_score',status='passed')])
        if write_log:
            self.log_dir.mkdir(parents=True,exist_ok=True)
            file=self.log_dir/(result['run_id']+'.json')
            result['audit_log']=str(file.relative_to(ROOT)) if file.is_relative_to(ROOT) else str(file)
            with file.open('x') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False)
        return result
