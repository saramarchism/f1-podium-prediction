"""Run the separately authorised FIA-qualifying/API-history trial with the fixed estimator."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / 'dist/sara_f1_submission_v7'
# Original scientific/runtime modules are imported from the unchanged checked delivery.
sys.path.insert(0, str(DELIVERY / 'src'))
from delivery_agent import DeliveryAgent
from delivery_feed import DeliveryFeed
from experimental_forecast import ExperimentalForecast
from fia_qualifying_bridge import FIAQualifyingFeed, validate_manifest, final_rows, name_key
from pypdf import PdfReader

DEADLINE = datetime.fromisoformat('2026-12-05T23:59:59.999999+04:00')
OUT = ROOT / 'results/experimental_fia_abu_dhabi_2026'


def native_match(manifest, directory):
    pdf = Path(directory) / manifest['classification']['local_file']
    text = '\n'.join(page.extract_text() for page in PdfReader(pdf).pages)
    extracted = final_rows(text)
    supplied = manifest['qualifying_rows']
    native = {name_key(r['name']): r['position'] for r in extracted}
    expected = {name_key(r['native_name']): int(r['position']) for r in supplied}
    if native != expected:
        raise ValueError('Normalized inputs differ from the actual native final classification')
    return len(extracted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--predict', action='store_true', help='Issue a separately recorded prospective forecast only after all guards pass')
    args = parser.parse_args()
    manifest_path = args.manifest.resolve(); directory = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())
    clock = lambda: datetime.now(timezone.utc)
    # The deadline limits usable information, not the computation timestamp.
    # Original prepare/predict guards require captures <= deadline and real
    # issuance before scheduled race start. No clock override or backdating.
    validate_manifest(manifest, directory, clock(), DEADLINE)
    count = native_match(manifest, directory)
    agent = DeliveryAgent(); feed = FIAQualifyingFeed(DeliveryFeed(), manifest, directory, clock, DEADLINE)
    with tempfile.TemporaryDirectory(prefix='fia-trial-logs-') as tmp:
        lab = ExperimentalForecast(agent, feed=feed, clock=clock, log_dir=tmp)
        status = lab.status(2026, 23)
        if not args.predict:
            print(json.dumps(dict(status=status, native_rows_checked=count, forecast_issued=False), ensure_ascii=False, indent=2)); return
        if not status['ready']: raise ValueError('Hybrid forecast is not ready')
        result = lab.predict(2026, 23)
        result['agent_version'] = 'experimental_fia_qualifying_bridge_v2'
        result['source_route'] = 'Official FIA final qualifying and entry list; structurally checked Jolpica historical extension'
        result['fia_first_final_publication_verified'] = True
        result['core_audit_equivalent'] = False
        result['qualifying_manifest_sha256'] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        result['qualifying_publication'] = manifest['published_at']
        result['native_qualifying_rows_checked'] = count
        result['computation_timing'] = 'Actual issue time may follow the information cutoff; every used source was captured before cutoff and forecast issuance precedes the scheduled race start.'
        for check in result['checks']:
            if check['name'] == 'Qualifying data':
                check['name'] = 'Official FIA final qualifying and entrant roster'
                check['detail'] = 'All22 normalized qualifying positions match the native final PDF and its population matches the reviewed official race-eligible entry list. New historical API data retain weaker verification.'
        result['warnings'] = [w for w in result['warnings'] if not any(term in w for term in [
            'API qualifying roster', 'first-final FIA publication is not independently'])]
        result['warnings'].extend([
            'Target qualifying positions and population use the reviewed first final FIA classification and entry list, not an API qualifying response.',
            'New historical API results still have weaker status/roster verification than the original core. This remains an experimental forecast.',
            'This source substitution was authorised before forecast issuance because API qualifying data were unavailable. No parameter tuning or forecast comparison selected this route.'])
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / (result['run_id'] + '.json')
        result['audit_log'] = str(path.relative_to(ROOT))
        with path.open('x') as stream: json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        print(json.dumps(dict(forecast_file=str(path), top_three=[r for r in result['entrants'] if r['selected']],
                             model_refitted=False, historical_scientific_results_changed=False), ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
