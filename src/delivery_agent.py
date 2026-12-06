"""Explicit numerical-delivery profile reusing the unchanged scoring implementation."""
import json
from datetime import datetime
from pathlib import Path

import joblib

from prediction_agent import PodiumAgent
from verified_momentum import read_csv
from delivery_integrity import ROOT, PROFILE, verify_delivery, load_delivery


class DeliveryAgent(PodiumAgent):
    def __init__(self, log_dir=None):
        self.delivery_profile = verify_delivery()  # Before loading trusted saved estimators.
        self.log_dir = Path(log_dir) if log_dir is not None else ROOT / 'results/delivery_agent_runs'
        self.model_manifest = json.loads((ROOT / 'data/freezes/2019_2025_final_model_v2.json').read_text())
        self.feature_manifest = json.loads((ROOT / 'data/freezes/2019_2025_momentum_features_v1.json').read_text())
        self.inputs, self.calendar, self.versions = load_delivery(self.delivery_profile)
        self.cached = {(r['raceId'], r['driverId']): r for r in read_csv(self.feature_manifest['feature_csv'])}
        self.races = {r['raceId']: r for r in read_csv('data/raw/races.csv')}
        self.drivers = {r['driverId']: r['forename'] + ' ' + r['surname'] for r in read_csv('data/raw/drivers.csv')}
        self.teams = {r['constructorId']: r['name'] for r in read_csv('data/raw/constructors.csv')}
        self.model = joblib.load(ROOT / self.model_manifest['model_artifact'])
        self.reference = joblib.load(ROOT / self.model_manifest['reference_artifact'])
        self.fit_end = max(datetime.fromisoformat(r['cutoff_local']) for r in self.inputs if r['split'] in {'train', 'validation'})
        self.available = {r['raceId'] for r in self.inputs if r['split'] == 'test' and datetime.fromisoformat(r['cutoff_local']) > self.fit_end}

    def _verify_runtime(self):
        verify_delivery()

    def predict(self, race_id, write_log=True, mode='delivery'):
        result = super().predict(race_id, write_log=False, mode=mode)
        result['agent_version'] = 'submission_numeric_v5'
        result['verification'] = dict(profile='submission_numeric_v5', numerical_integrity='passed',
            original_source_audit='preserved in original manifests and decision records',
            native_documents_bundled=False, native_documents_rechecked_this_run=False,
            historical_values_from_original_audit=True, original_cutoff_and_model_unchanged=True)
        result['trace'][0] = dict(step='verify_delivered_numerical_artifacts', status='passed',
                                  native_document_audit='not rerun; original evidence not distributed')
        result['warnings'].insert(0, 'Delivery profile: original FIA/F1 documents were consulted during development but are not bundled because blanket redistribution permission was not established. This run verifies delivered numerical artifacts and rebuilds features; it does not recheck the original documents. See the audit section.')
        if write_log:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            file = self.log_dir / (result['run_id'] + '.json')
            result['audit_log'] = str(file.relative_to(ROOT)) if file.is_relative_to(ROOT) else str(file)
            with file.open('x') as stream:
                json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        return result
