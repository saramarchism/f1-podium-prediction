"""Read and computationally verify an issued trial; never issue or overwrite a forecast."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from delivery_integrity import ROOT
from experimental_feed import JolpicaFeed, FeedError
from experimental_forecast import ExperimentalForecast
from momentum import build_momentum
from momentum_model import features
from podium_model import top_three

TRIAL = 'support/prospective_trial'


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


class FrozenTrialFeed(JolpicaFeed):
    """Replay only the recorded responses; this class never makes network calls."""
    def __init__(self, directory, record, metadata, qualifying):
        self.directory = Path(directory)
        self.record = record
        self.metadata = metadata
        self.qualifying = qualifying
        # An explicitly retrospective computational replay, not a prospective
        # issue time. The verification response reports the actual current time.
        self.clock = lambda: datetime.fromisoformat(record['created_at'])

    def _page(self, url, asof=None):
        candidates = [s for s in self.metadata if s['source_url'] == url and s['included_body'] and
            datetime.fromisoformat(s['retrieved_at']) <= min(self.clock(), asof or self.clock())]
        if not candidates: raise FeedError('No eligible recorded response exists for this replay')
        selected = max(candidates, key=lambda s: s['retrieved_at'])
        path = self.directory / 'api_snapshots' / selected['snapshot_file']
        if digest(path) != selected['sha256']: raise FeedError('Recorded API body changed')
        return json.loads(path.read_text()), deepcopy(selected)

    def table(self, year, kind='schedule', round_number=None, asof=None):
        if int(year) == 2026 and kind == 'qualifying' and int(round_number or 0) == 23:
            cutoff = datetime.fromisoformat(self.record['qualifying_day_deadline'])
            if asof is None or asof > cutoff: raise FeedError('Recorded qualifying cutoff required')
            sources = [deepcopy(s) for s in self.metadata if s.get('source_kind') == 'official_fia']
            if len(sources) != 3 or any(datetime.fromisoformat(s['retrieved_at']) > asof for s in sources):
                raise FeedError('FIA qualifying provenance is incomplete or late')
            return [dict(season='2026', round='23', QualifyingResults=deepcopy(self.qualifying['qualifying_rows']))], sources
        return super().table(year, kind, round_number, asof)


class StoredTrial:
    def __init__(self, agent, directory=None):
        self.agent = agent
        self.directory = Path(directory) if directory is not None else ROOT / TRIAL

    def load(self):
        self.agent._verify_runtime()
        receipt = json.loads((self.directory / 'receipt.json').read_text())
        for name, sha in receipt['files_sha256'].items():
            path = (self.directory / name).resolve()
            if not path.is_relative_to(self.directory.resolve()) or digest(path) != sha:
                raise ValueError('Stored prospective artifact changed: ' + name)
        record = json.loads((self.directory / 'forecast_as_issued.json').read_text())
        if digest(self.directory / 'forecast_as_issued.json') != receipt['forecast_original_sha256']:
            raise ValueError('Issued forecast differs from its original receipt')
        created = datetime.fromisoformat(record['created_at'])
        start = datetime.fromisoformat(record['scheduled_start'])
        cutoff = datetime.fromisoformat(record['qualifying_day_deadline'])
        if not created < start or datetime.fromisoformat(record['asof']) > cutoff:
            raise ValueError('Stored forecast chronology is invalid')
        if record['model_sha256'] != digest(ROOT / self.agent.model_manifest['model_artifact']):
            raise ValueError('Saved trial model differs from delivered estimator')
        if any(datetime.fromisoformat(s['retrieved_at']) > cutoff for s in record['sources']):
            raise ValueError('Stored source is later than the original information cutoff')
        return record

    def response(self):
        return dict(section='experimental',mode='saved_fia_trial',is_new_forecast=False,
            record=self.load(),native_documents_rechecked=False,
            notice='Original prospective record. Opening this page does not issue a new forecast or change its timestamp.')

    def verify_calculation(self):
        record = self.load()
        metadata = json.loads((self.directory / 'source_metadata.json').read_text())
        qualifying = json.loads((self.directory / 'qualifying_numerical_inputs.json').read_text())
        feed = FrozenTrialFeed(self.directory, record, metadata, qualifying)
        lab = ExperimentalForecast(self.agent, feed=feed, clock=feed.clock)
        state = lab.prepare(2026, 23)
        if not state['ready']: raise ValueError('Recorded input replay does not pass its historical readiness checks')
        generated = build_momentum(state['inputs'], state['calendar'], state['versions'])
        frame = pd.DataFrame([{**row, **lag} for row, lag in zip(state['inputs'], generated)])
        if len(frame) != len(record['entrants']): raise ValueError('Recorded entrant population differs')
        with threadpool_limits(limits=1):
            probability = self.agent.model.predict_proba(features(frame, 'qualifying_driver_team'))[:, 1]
        selected = top_three(frame[['raceId', 'driverId']].assign(probability=probability))
        expected = {r['driver_id']: r for r in record['entrants']}
        count = 0
        for index, row in frame.iterrows():
            previous = expected[row['driverId']]
            for name in self.agent.model_manifest['features']:
                actual, old = row[name], previous['numeric_features'][name]
                if pd.isna(actual) and old is None: pass
                elif old is None or pd.isna(actual) or abs(float(actual) - old) > 1e-12:
                    raise ValueError('Recorded feature reconstruction differs: ' + name)
                count += 1
            if abs(float(probability[index]) - previous['probability']) > 1e-12 or bool(selected.iloc[index]) != previous['selected']:
                raise ValueError('Recorded forecast probability/selection differs')
        self.agent._verify_runtime()
        return dict(status='passed',verified_at=datetime.now(timezone.utc).isoformat(),
            original_forecast_issued_at=record['created_at'],original_run_id=record['run_id'],
            entrants_checked=len(frame),feature_values_checked=count,all_probabilities_and_selections_match=True,
            model_fitted=False,new_forecast_issued=False,network_used=False,native_documents_rechecked=False,
            notice='Computational replay from recorded numerical/API inputs; original native FIA source review is documented, not rerun.')
