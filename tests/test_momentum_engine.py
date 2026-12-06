"""Synthetic scenarios only: no real historical data are certified by tests."""
import sys
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from momentum import RaceResult, ResultVersion, build_momentum


def version(race, published, positions=(1,4,2,3), vid='v1', certified=True):
    rows = tuple(RaceResult(str(i+1), 'X' if i < 2 else 'Y', p,
                           'classified' if p is not None else 'not_classified') for i,p in enumerate(positions))
    return ResultVersion(race, datetime.fromisoformat(published), vid, '0'*64, certified, rows)


def prediction(race, driver='1', team='X', cutoff='2020-03-01T20:00:00+00:00'):
    return dict(raceId=race,driverId=driver,constructorId=team,cutoff_local=cutoff)


class MomentumIntegrity(unittest.TestCase):
    def test_team_resets_driver_history_survives_season_boundary(self):
        calendar = {'a':(2019,1),'b':(2020,1)}
        result = build_momentum([prediction('b')], calendar, [version('a','2019-12-01T20:00:00+00:00')])[0]
        self.assertEqual(result['team_history_gp_count'], 0)
        self.assertIsNone(result['team_recent_podium_rate'])
        self.assertEqual(result['driver_history_count'], 1)

    def test_current_race_never_enters_history(self):
        calendar = {'a':(2020,1),'b':(2020,2)}
        old = version('a','2020-01-01T20:00:00+00:00')
        impossible_current = version('b','2020-01-02T20:00:00+00:00', positions=(4,1,2,3))
        before = build_momentum([prediction('b')], calendar, [old])
        after = build_momentum([prediction('b')], calendar, [old,impossible_current])
        self.assertEqual(before, after)
        self.assertEqual(after[0]['history_raceIds'], 'a')

    def test_both_teammates_get_identical_team_momentum(self):
        out = build_momentum([prediction('b'),prediction('b','2')], {'a':(2020,1),'b':(2020,2)},
                             [version('a','2020-01-01T20:00:00+00:00')])
        self.assertEqual(out[0]['team_recent_mean_classified_finish'], 2.5)
        self.assertEqual(out[0]['team_recent_mean_classified_finish'], out[1]['team_recent_mean_classified_finish'])
        self.assertNotEqual(out[0]['driver_recent_mean_classified_finish'], out[1]['driver_recent_mean_classified_finish'])

    def test_later_revision_not_available_at_cutoff(self):
        calendar = {'a':(2020,1),'b':(2020,2)}
        original = version('a','2020-01-01T20:00:00+00:00',vid='original')
        amendment = version('a','2020-04-01T20:00:00+00:00',(4,1,2,3),vid='amended')
        row = build_momentum([prediction('b')],calendar,[original,amendment])[0]
        self.assertEqual(row['driver_recent_mean_classified_finish'], 1)
        self.assertEqual(row['history_version_ids'], 'original')
        later = prediction('b',cutoff='2020-04-02T20:00:00+00:00')
        self.assertEqual(build_momentum([later],calendar,[original,amendment])[0]['driver_recent_mean_classified_finish'],4)

    def test_known_unverified_new_version_blocks_fallback(self):
        calendar = {'a':(2020,1),'b':(2020,2)}
        original = version('a','2020-01-01T20:00:00+00:00')
        amended = version('a','2020-02-01T20:00:00+00:00',vid='new',certified=False)
        with self.assertRaisesRegex(ValueError,'Uncertified'):
            build_momentum([prediction('b')],calendar,[original,amended])

    def test_missing_gp_is_not_silently_removed(self):
        with self.assertRaisesRegex(ValueError,'History gap'):
            build_momentum([prediction('c')],{'a':(2020,1),'b':(2020,2),'c':(2020,3)},
                           [version('a','2020-01-01T20:00:00+00:00')])

    def test_new_driver_and_first_gp_have_missing_means_not_zero(self):
        first = build_momentum([prediction('a')],{'a':(2020,1)},[])[0]
        self.assertEqual(first['driver_history_count'],0)
        self.assertIsNone(first['driver_recent_mean_classified_finish'])
        new = build_momentum([prediction('b','999')],{'a':(2020,1),'b':(2020,2)},
                             [version('a','2020-01-01T20:00:00+00:00')])[0]
        self.assertIsNone(new['driver_recent_podium_rate'])
        self.assertEqual(new['team_history_gp_count'],1)

    def test_nc_has_no_invented_finishing_rank(self):
        out = build_momentum([prediction('b','2')],{'a':(2020,1),'b':(2020,2)},
                             [version('a','2020-01-01T20:00:00+00:00',(1,None,2,3))])[0]
        self.assertIsNone(out['driver_recent_mean_classified_finish'])
        self.assertEqual(out['driver_recent_unclassified_rate'],1)
        self.assertEqual(out['driver_classified_history_count'],0)
        self.assertEqual(out['team_recent_mean_classified_finish'],1)
        self.assertEqual(out['team_recent_unclassified_rate'],.5)

    def test_last_five_are_gp_not_ten_teammate_rows(self):
        calendar = {str(i):(2020,i) for i in range(1,8)}
        versions = [version(str(i),f'2020-01-{i:02}T20:00:00+00:00') for i in range(1,7)]
        out = build_momentum([prediction('7')],calendar,versions)[0]
        self.assertEqual(out['team_history_gp_count'],5)
        self.assertEqual(out['team_season_gp_count'],6)
        self.assertEqual(out['driver_history_count'],5)
        self.assertEqual(out['team_recent_entry_count'],10)

    def test_excluded_prediction_event_still_supplies_history(self):
        out = build_momentum([prediction('b')],{'excluded_a':(2020,1),'b':(2020,2)},
                             [version('excluded_a','2020-01-01T20:00:00+00:00')])[0]
        self.assertEqual(out['history_raceIds'],'excluded_a')

    def test_ambiguous_same_time_versions_are_rejected(self):
        v = version('a','2020-01-01T20:00:00+00:00')
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            build_momentum([prediction('b')],{'a':(2020,1),'b':(2020,2)},[v,replace(v,version_id='v2')])


if __name__ == '__main__':
    unittest.main()
