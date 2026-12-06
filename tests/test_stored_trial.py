"""Recorded case replay must work offline and must never issue a replacement forecast."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


@unittest.skipUnless((ROOT/'support/prospective_trial/receipt.json').exists(),'Run in v8 delivery')
class StoredTrialChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from delivery_agent import DeliveryAgent
        from stored_trial import StoredTrial
        cls.agent=DeliveryAgent();cls.trial=StoredTrial(cls.agent)

    def test_record_is_original_not_a_new_forecast(self):
        data=self.trial.response()
        original=json.loads((ROOT/'support/prospective_trial/forecast_as_issued.json').read_text())
        self.assertEqual(data['record'],original)
        self.assertFalse(data['is_new_forecast']);self.assertFalse(data['native_documents_rechecked'])
        self.assertEqual([r['driver'] for r in original['entrants'] if r['selected']],
                         ['Andrea Kimi Antonelli','George Russell','Max Verstappen'])

    def test_all_features_probabilities_and_selections_replay_without_network_or_fit(self):
        before=(ROOT/'support/prospective_trial/forecast_as_issued.json').read_bytes()
        with patch('experimental_feed.urlopen',side_effect=AssertionError('No network during replay')), \
             patch.object(self.agent.model,'fit',side_effect=AssertionError('No fitting')):
            result=self.trial.verify_calculation()
        self.assertEqual(result['feature_values_checked'],330);self.assertEqual(result['entrants_checked'],22)
        self.assertTrue(result['all_probabilities_and_selections_match'])
        self.assertFalse(result['new_forecast_issued']);self.assertFalse(result['network_used'])
        self.assertEqual((ROOT/'support/prospective_trial/forecast_as_issued.json').read_bytes(),before)

    def test_corrupt_record_is_rejected(self):
        with patch('stored_trial.digest',return_value='0'*64):
            with self.assertRaisesRegex(ValueError,'changed'):self.trial.load()

    def test_current_clock_does_not_relabel_original_issue(self):
        original=self.trial.load()
        verification=self.trial.verify_calculation()
        self.assertEqual(verification['original_forecast_issued_at'],original['created_at'])
        self.assertNotEqual(verification['verified_at'],original['created_at'])
        self.assertFalse(verification['new_forecast_issued'])

    def test_http_separate_saved_and_live_routes_and_post_verification(self):
        spec=importlib.util.spec_from_file_location('trial_server',ROOT/'src/88_serve_delivery_agent.py')
        web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
        class OfflineLiveLab:
            def races(self):return dict(section='experimental',races=[],sources=[])
        server=ThreadingHTTPServer(('127.0.0.1',0),web.make_handler(self.agent,OfflineLiveLab()))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(base+'/experimental') as response:
                page=response.read().decode();self.assertIn('Open saved FIA forecast',page);self.assertIn('live API workflow',page)
            with urlopen(base+'/api/experimental/saved-trial') as response:
                data=json.load(response);self.assertFalse(data['is_new_forecast'])
            with urlopen(base+'/api/experimental/races') as response:self.assertEqual(json.load(response)['races'],[])
            with self.assertRaises(HTTPError) as error:urlopen(base+'/api/experimental/verify-trial')
            self.assertEqual(error.exception.code,405)
            with patch('experimental_feed.urlopen',side_effect=AssertionError('No network')):
                with urlopen(Request(base+'/api/experimental/verify-trial',method='POST',data=b'')) as response:
                    result=json.load(response);self.assertEqual(result['feature_values_checked'],330)
                    self.assertFalse(result['new_forecast_issued'])
        finally:server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
