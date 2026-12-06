"""Delivery is tested in the exported candidate, never by relaxing the original audit."""
import csv
import importlib.util
import json
import math
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from delivery_agent import DeliveryAgent
from delivery_integrity import verify_delivery


@unittest.skipUnless((ROOT / 'data/delivery/profile_v5.json').exists(), 'Run this profile in the exported delivery candidate')
class DeliveryProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = DeliveryAgent()

    def test_native_bodies_absent_but_numerical_integrity_passes(self):
        self.assertFalse((ROOT / 'data/official').exists())
        profile = verify_delivery()
        # Installed dependency assets are not selected delivery files: matplotlib
        # ships its own PDF icons inside .venv, which never enters the ZIP.
        # Only Sara Marchi's authored reflection may be distributed as a PDF.
        self.assertEqual([file for file in profile['files_sha256'] if file.lower().endswith('.pdf')], ['REFLECTION.pdf'])
        self.assertTrue((ROOT / 'REFLECTION.pdf').read_bytes().startswith(b'%PDF-'))
        self.assertFalse(profile['native_documents_bundled'])
        self.assertEqual(len(self.agent.list_races()), 48)

    def test_all_saved_probabilities_and_selections_match_without_refitting(self):
        with (ROOT / 'results/final_test_v2/predictions_before_label_join.csv').open() as stream:
            expected = {(r['raceId'], r['driverId']): r for r in csv.DictReader(stream)}
        count = 0
        with patch.object(self.agent.model, 'fit', side_effect=AssertionError('No refit')):
            for race in self.agent.list_races():
                result = self.agent.predict(race['race_id'], write_log=False)
                self.assertEqual(len(result['top_three']), 3)
                self.assertFalse(result['verification']['native_documents_rechecked_this_run'])
                self.assertEqual(result['trace'][0]['step'], 'verify_delivered_numerical_artifacts')
                for driver in result['entrants']:
                    saved = expected[race['race_id'], driver['driver_id']]
                    self.assertAlmostEqual(driver['probability'], float(saved['probability']), places=12)
                    self.assertEqual(driver['selected'], saved['top3_pick'] == '1')
                    self.assertNotIn('podium', driver)
                    count += 1
        self.assertEqual(count, 958)

    def test_corruption_blocks_before_model_load(self):
        with patch('delivery_integrity.sha', return_value='0' * 64), patch('delivery_agent.joblib.load') as load:
            with self.assertRaisesRegex(ValueError, 'changed'):
                DeliveryAgent()
            load.assert_not_called()

    def test_missing_earlier_history_still_blocks(self):
        original = self.agent.versions
        self.agent.versions = original[1:]
        try:
            with self.assertRaises(ValueError):
                self.agent.predict('1121', write_log=False)
        finally:
            self.agent.versions = original

    def test_training_period_unverified_and_path_requests_rejected(self):
        for value in ['1011', '1098', '2026', '../data', '9999']:
            with self.assertRaises(ValueError):
                self.agent.predict(value, write_log=False)

    def test_explanation_and_log_preserve_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.agent.log_dir; self.agent.log_dir = Path(tmp)
            try:
                result = self.agent.predict('1121')
                saved = json.loads(next(Path(tmp).glob('*.json')).read_text())
                self.assertEqual(saved, result)
                self.assertEqual(result['agent_version'], 'submission_numeric_v5')
                self.assertIn('not bundled', result['warnings'][0])
                for driver in result['entrants']:
                    score = driver['score_explanation']
                    logit = score['intercept'] + sum(score['grouped_log_odds'].values())
                    self.assertAlmostEqual(1 / (1 + math.exp(-logit)), driver['probability'], places=12)
            finally:
                self.agent.log_dir = old

    def test_http_audit_pages_and_path_allowlist(self):
        spec = importlib.util.spec_from_file_location('delivery_server', ROOT / 'src/88_serve_delivery_agent.py')
        web = importlib.util.module_from_spec(spec); spec.loader.exec_module(web)
        from experimental_forecast import ExperimentalForecast
        server = ThreadingHTTPServer(('127.0.0.1', 0), web.make_handler(self.agent, ExperimentalForecast(self.agent)))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            for path, phrase in [('/', 'not reproduced here'), ('/experimental', 'not reproduced here'),
                                 ('/audit', 'general redistribution permission'), ('/audit/file?id=scope', 'not reproduced')]:
                with urlopen(base + path) as response:
                    self.assertIn(phrase, response.read().decode())
            with urlopen(base + '/api/audit') as response:
                self.assertEqual(json.load(response)['calendar_gp'], 152)
            with urlopen(base + '/app.js') as response:
                script = response.read().decode()
                self.assertIn('Numerical artifacts and historical features verified', script)
                self.assertNotIn('Sources and historical features verified', script)
            for path, status in [('/audit/file?id=../../README.md', 404), ('/audit/file', 422)]:
                with self.assertRaises(HTTPError) as error:
                    urlopen(base + path)
                self.assertEqual(error.exception.code, status)
        finally:
            server.shutdown(); server.server_close(); thread.join()


if __name__ == '__main__':
    unittest.main()
