"""Regress the independent audit's cache failure without any public API calls."""
import hashlib
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


@unittest.skipUnless((ROOT / 'data/delivery/profile_v5.json').exists(), 'Run in the v5 delivery')
class CacheSafety(unittest.TestCase):
    def test_successful_refresh_http_replay_audit_and_fresh_process(self):
        from delivery_agent import DeliveryAgent
        from delivery_feed import DeliveryFeed
        from delivery_integrity import verify_delivery
        from experimental_forecast import ExperimentalForecast
        now = datetime(2026, 12, 4, 20, tzinfo=timezone.utc)
        profile = verify_delivery()
        original = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                    for p in profile['files_sha256']}
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'runtime'
            feed = DeliveryFeed(directory=directory, clock=lambda: now)
            before = (directory / 'index.json').read_bytes()
            agent = DeliveryAgent()
            lab = ExperimentalForecast(agent, feed=feed, clock=lambda: now)
            spec = importlib.util.spec_from_file_location('cache_web', ROOT / 'src/88_serve_delivery_agent.py')
            web = importlib.util.module_from_spec(spec); spec.loader.exec_module(web)
            server = ThreadingHTTPServer(('127.0.0.1', 0), web.make_handler(agent, lab))
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            base = f'http://127.0.0.1:{server.server_port}'
            payload = json.dumps(dict(MRData=dict(total='0', RaceTable=dict(Races=[])))).encode()
            class Response:
                def __enter__(self): return self
                def __exit__(self, *args): pass
                def read(self, size): return payload
            try:
                with patch('experimental_feed.urlopen', return_value=Response()) as network, patch('experimental_feed.time.sleep'):
                    with urlopen(base + '/api/experimental/races') as response:
                        self.assertEqual(json.load(response)['races'], [])
                    self.assertEqual(network.call_count, 2)
                self.assertNotEqual(before, (directory / 'index.json').read_bytes())
                agent._verify_runtime()
                for route in ['/api/audit', '/audit/file?id=cache_fix', '/api/predict?race_id=1121']:
                    with urlopen(base + route) as response:
                        self.assertEqual(response.status, 200)
                # A different interpreter process loads the actual delivered
                # estimators and reads the refreshed store without reseeding it.
                code = '''import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'src'))
from delivery_agent import DeliveryAgent
from delivery_feed import DeliveryFeed
agent = DeliveryAgent()
agent._verify_runtime()
assert len(agent.predict('1121', write_log=False)['top_three']) == 3
feed = DeliveryFeed(directory=sys.argv[1])
assert feed._index()
'''
                run = subprocess.run([sys.executable, '-s', '-B', '-c', code, str(directory)], cwd=ROOT,
                                     capture_output=True, text=True, timeout=30)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(original, {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in original})
                verify_delivery()
            finally:
                server.shutdown(); server.server_close(); thread.join()

    def test_snapshot_corruption_rejected_without_reseeding(self):
        from delivery_feed import DeliveryFeed
        from experimental_feed import FeedError
        now = datetime(2026, 12, 4, 20, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'runtime'
            feed = DeliveryFeed(directory=directory, clock=lambda: now)
            record = next(iter(feed._index().values()))[0]
            path = directory / record['snapshot_file']
            path.write_bytes(b'corrupt body')
            restarted = DeliveryFeed(directory=directory, clock=lambda: now)
            self.assertEqual(path.read_bytes(), b'corrupt body')
            with self.assertRaisesRegex(FeedError, 'hash mismatch'):
                restarted._read(record)
            with self.assertRaisesRegex(FeedError, 'identity'):
                restarted._read({**record, 'snapshot_file': '../index.json'})

    def test_default_store_separate_seed_and_immutable_corruption_still_blocked(self):
        from delivery_feed import DeliveryFeed
        from delivery_integrity import verify_delivery
        from experimental_feed import FeedError
        from delivery_agent import DeliveryAgent
        profile = verify_delivery()
        seed = ROOT / profile['experimental_cache']['immutable_seed']
        feed = DeliveryFeed()
        self.assertEqual(feed.directory, ROOT / profile['experimental_cache']['runtime_directory'])
        self.assertTrue((feed.directory / 'index.json').exists())
        self.assertFalse(any(p.startswith('data/experimental/runtime_cache/') for p in profile['files_sha256']))
        self.assertIn('data/experimental/jolpica/index.json', profile['files_sha256'])
        with self.assertRaisesRegex(FeedError, 'immutable'):
            DeliveryFeed(directory=seed)
        with patch('delivery_integrity.sha', return_value='0' * 64), patch('delivery_agent.joblib.load') as load:
            with self.assertRaisesRegex(ValueError, 'changed'):
                DeliveryAgent()
            load.assert_not_called()
            with self.assertRaisesRegex(ValueError, 'changed'):
                DeliveryFeed()

    def test_late_fetch_still_rejected(self):
        from delivery_feed import DeliveryFeed
        from experimental_feed import FeedError
        now = datetime(2026, 12, 4, 20, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            feed = DeliveryFeed(directory=Path(tmp) / 'cache', clock=lambda: now)
            with patch('experimental_feed.urlopen', side_effect=AssertionError('No late network fetch')):
                with self.assertRaisesRegex(FeedError, 'before this race'):
                    feed.table(2026, asof=now - timedelta(days=30))
