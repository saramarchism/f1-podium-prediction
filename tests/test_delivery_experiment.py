"""Synthetic future scenarios. No fixture is a real forecast or source certification."""
import copy
import hashlib
import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from datetime import datetime,timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from delivery_agent import DeliveryAgent as PodiumAgent
from experimental_feed import JolpicaFeed,FeedError
from experimental_forecast import ExperimentalForecast
spec=importlib.util.spec_from_file_location('separate_sections',ROOT/'src/78_serve_separate_sections.py')
web=importlib.util.module_from_spec(spec);spec.loader.exec_module(web)
NOW=datetime(2026,3,15,18,tzinfo=timezone.utc)


def entry(index,result=False):
    value=dict(Driver=dict(driverId='max_verstappen' if index==0 else f'test_driver_{index}',givenName='Test',familyName=f'Driver{index}'),
        Constructor=dict(constructorId=f'test_team_{index//2}',name=f'Test Team{index//2}'),position=str(index+1))
    if result:value.update(positionText=str(index+1),status='Finished',laps='60')
    return value


class FixtureFeed:
    def __init__(self):
        self.q=[entry(i) for i in range(20)]
        self.previous=dict(season='2026',round='1',raceName='Synthetic previous GP',date='2026-03-01',time='13:00:00Z',Circuit=dict(circuitId='yas_marina'))
        self.target=dict(season='2026',round='2',raceName='Synthetic future GP',date='2026-03-16',time='13:00:00Z',
            Qualifying=dict(date='2026-03-15',time='12:00:00Z'),Circuit=dict(circuitId='yas_marina'))
        self.results=[{**self.previous,'Results':[entry(i,True) for i in range(20)]}]
        self.record=dict(source_url='https://example.invalid/synthetic-api',retrieved_at='2026-03-15T17:00:00+00:00',sha256='0'*64,snapshot_file='synthetic.json')

    def table(self,year,kind='schedule',round_number=None,asof=None):
        if year==2025:return [dict(season='2025',round='24',Results=[entry(i,True) for i in range(20)])],[self.record]
        if kind=='schedule':return [self.previous,self.target],[self.record]
        if kind=='qualifying':return ([{**self.target,'QualifyingResults':self.q}] if self.q else []),[self.record]
        return self.results,[self.record]


class ExperimentalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.core=PodiumAgent()

    def lab(self,feed=None,clock=None,log_dir=None):return ExperimentalForecast(self.core,feed or FixtureFeed(),clock or (lambda:NOW),log_dir)

    def test_synthetic_future_can_predict_without_target_outcome_or_refitting(self):
        with tempfile.TemporaryDirectory() as tmp:
            lab=self.lab(log_dir=tmp)
            with patch.object(self.core.model,'fit',side_effect=AssertionError('No refit')):
                result=lab.predict(2026,2)
            self.assertEqual(len([r for r in result['entrants'] if r['selected']]),3)
            self.assertIs(result['core_audit_equivalent'],False)
            self.assertIs(result['model_retrained'],False)
            self.assertFalse(any('podium' in r for r in result['entrants']))
            self.assertEqual(len(list(Path(tmp).glob('*.json'))),1)
            self.assertTrue(all('exp_2026_2' not in r['history_race_ids'] for r in result['entrants']))
            former_test_versions={v.version_id for v in self.core.versions if self.core.calendar[v.race_id][0] in {2024,2025}}
            self.assertTrue(any(former_test_versions.intersection(r['history_version_ids']) for r in result['entrants']))

    def test_missing_qualifying_and_history_block_without_creating_log(self):
        for missing in ['qualifying','history']:
            feed=FixtureFeed()
            if missing=='qualifying':feed.q=[]
            else:feed.results=[]
            with tempfile.TemporaryDirectory() as tmp:
                lab=self.lab(feed,log_dir=tmp)
                self.assertFalse(lab.status(2026,2)['ready'])
                with self.assertRaisesRegex(FeedError,'unavailable'):lab.predict(2026,2)
                self.assertFalse(list(Path(tmp).iterdir()))

    def test_partial_qualifying_population_is_not_accepted(self):
        feed=FixtureFeed();feed.q=feed.q[:15]
        self.assertFalse(self.lab(feed).status(2026,2)['ready'])

    def test_future_or_post_deadline_source_and_started_race_block(self):
        feed=FixtureFeed();feed.record['retrieved_at']='2026-03-15T20:30:00+00:00'
        with self.assertRaisesRegex(FeedError,'snapshot'):self.lab(feed).status(2026,2)
        with self.assertRaisesRegex(FeedError,'start has passed'):
            self.lab(clock=lambda:datetime(2026,3,16,14,tzinfo=timezone.utc)).status(2026,2)

    def test_target_outcome_in_api_blocks_prospective_claim(self):
        feed=FixtureFeed();feed.results.append({**feed.target,'Results':[entry(i,True) for i in range(20)]})
        with self.assertRaisesRegex(FeedError,'target race outcome'):self.lab(feed).predict(2026,2)

    def test_same_day_and_unknown_timezone_require_review(self):
        feed=FixtureFeed();feed.target['Qualifying']['date']='2026-03-16'
        with self.assertRaisesRegex(FeedError,'Same-day'):self.lab(feed).status(2026,2)
        feed=FixtureFeed();feed.target['Circuit']['circuitId']='unknown_track'
        with self.assertRaisesRegex(FeedError,'timezone'):self.lab(feed).status(2026,2)

    def test_experimental_lap_coverage_does_not_invent_nc_rank(self):
        feed=FixtureFeed();result=feed.results[0]
        last=result['Results'][-1];last.update(status='Retired',laps='53')
        lab=self.lab(feed);version=lab._version(result,[feed.record],'exp_2026_1')
        self.assertIsNone(version.rows[-1].position)
        last['laps']='54'
        self.assertEqual(lab._version(result,[feed.record],'exp_2026_1').rows[-1].position,20)
        self.assertFalse(hasattr(version,'certified'))

    def test_duplicate_identity_rejected(self):
        feed=FixtureFeed();feed.q[-1]=copy.deepcopy(feed.q[0])
        with self.assertRaisesRegex(FeedError,'identity'):self.lab(feed).predict(2026,2)

    def test_unknown_id_uses_stable_namespace_not_car_number(self):
        lab=self.lab();record=entry(3);first=lab._identity(record)
        record['number']='1'
        self.assertEqual(lab._identity(record),first)
        self.assertGreater(int(first[0]),10**12)

    def test_snapshot_after_cutoff_is_not_fetched_or_silently_substituted(self):
        with tempfile.TemporaryDirectory() as tmp:
            feed=JolpicaFeed(tmp,clock=lambda:NOW)
            with patch('experimental_feed.urlopen') as network:
                with self.assertRaisesRegex(FeedError,'No captured'):feed._page('https://api.jolpi.ca/ergast/f1/2026.json',NOW.replace(hour=17))
                network.assert_not_called()

    def test_snapshot_cache_hash_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            feed=JolpicaFeed(tmp,clock=lambda:NOW)
            (Path(tmp)/'snapshot.json').write_text('{}')
            with self.assertRaisesRegex(FeedError,'hash mismatch'):
                feed._read(dict(snapshot_file='snapshot.json',sha256='0'*64))

    def test_pre_deadline_cached_snapshot_is_used_instead_of_later_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);url='https://api.jolpi.ca/ergast/f1/2026.json';records=[]
            for hour,value in [(16,'old'),(18,'new')]:
                body=json.dumps(dict(value=value)).encode();digest=hashlib.sha256(body).hexdigest()
                name=digest+'.json';(directory/name).write_bytes(body)
                records.append(dict(source_url=url,retrieved_at=NOW.replace(hour=hour).isoformat(),sha256=digest,snapshot_file=name))
            (directory/'index.json').write_text(json.dumps({url:records}))
            with patch('experimental_feed.urlopen') as network:
                payload,_=JolpicaFeed(tmp,clock=lambda:NOW)._page(url,NOW.replace(hour=17))
                self.assertEqual(payload['value'],'old');network.assert_not_called()

    def test_race_morning_uses_prior_calendar_capture_not_fresh_metadata(self):
        feed=FixtureFeed();original=feed.table
        def table(year,kind='schedule',round_number=None,asof=None):
            rows,records=original(year,kind,round_number,asof)
            if asof is None:records=[{**feed.record,'retrieved_at':'2026-03-16T09:00:00+00:00'}]
            return rows,records
        with patch.object(feed,'table',side_effect=table):
            state=self.lab(feed,clock=lambda:datetime(2026,3,16,10,tzinfo=timezone.utc)).status(2026,2)
        self.assertTrue(state['ready'])
        self.assertTrue(all(s['retrieved_at']<'2026-03-16' for s in state['sources']))

    def test_new_driver_missing_history_is_json_null_and_still_logged(self):
        feed=FixtureFeed();feed.q[-1]['Driver']['driverId']='brand_new_driver'
        with tempfile.TemporaryDirectory() as tmp:
            result=self.lab(feed,log_dir=tmp).predict(2026,2)
            new=next(r for r in result['entrants'] if r['source_identity']['driver_ref']=='brand_new_driver')
            self.assertEqual(new['driver_history_count'],0)
            self.assertIsNone(new['driver_recent_podium_rate'])
            saved=json.loads(next(Path(tmp).glob('*.json')).read_text())
            self.assertEqual(saved,result)

    def test_feed_outage_does_not_disable_verified_historical_endpoints(self):
        lab=self.lab()
        with patch.object(lab.feed,'table',side_effect=FeedError('Public feed unavailable')):
            with self.assertRaisesRegex(FeedError,'unavailable'):lab.races()
            self.assertEqual(len(self.core.list_races()),48)
            self.assertEqual(len(self.core.predict('1121',write_log=False)['top_three']),3)

    def test_calendar_can_show_next_season_after_current_season_finishes(self):
        feed=FixtureFeed();future={**feed.target,'season':'2027','date':'2027-03-16'}
        def table(year,*args,**kwargs):return ([feed.target] if year==2026 else [future]),[feed.record]
        with patch.object(feed,'table',side_effect=table):
            result=self.lab(feed,clock=lambda:datetime(2026,12,7,tzinfo=timezone.utc)).races()
        self.assertEqual([r['year'] for r in result['races']],[2027])

    def test_distinct_routes_and_experimental_post_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            lab=self.lab(log_dir=tmp);server=ThreadingHTTPServer(('127.0.0.1',0),web.make_handler(self.core,lab))
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
            try:
                with urlopen(base+'/') as r:
                    text=r.read().decode();self.assertIn('Verified historical replay',text);self.assertNotIn('class="experimental"',text)
                with urlopen(base+'/experimental') as r:
                    text=r.read().decode();self.assertIn('class="experimental"',text);self.assertIn('not yet validated',text)
                with urlopen(base+'/api/experimental/status?year=2026&round=2') as r:self.assertTrue(json.load(r)['ready'])
                request=Request(base+'/api/experimental/forecast',data=b'{"year":2026,"round":2}',headers={'Content-Type':'application/json'},method='POST')
                with urlopen(request) as r:self.assertEqual(json.load(r)['section'],'experimental')
                with self.assertRaises(HTTPError) as error:urlopen(base+'/api/experimental/forecast')
                self.assertEqual(error.exception.code,405)
            finally:server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
