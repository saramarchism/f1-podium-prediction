import math
import sys
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from predict import eligible_for_inference
from project import CANDIDATES, features, fit, load_json, selections, verify_inputs
from reconcile import archive_stamp, cutoff
from run import evaluate, selected_events


class TemporalTests(unittest.TestCase):
    def setUp(self):
        self.stamp = datetime.fromisoformat("2025-03-15T23:59:59+11:00")

    def get_features(self, history, team="131"):
        return features(3, "830", team, 2025, self.stamp, "2025-03-16", history)

    def test_strict_cutoff_and_previous_race_guard(self):
        snapshot = dict(year=2025, race_date="2025-03-01",
                        available_at="2025-03-01T22:00:00+00:00", participants=["830"],
                        podium=["830"], podium_teams=["131"])
        same_instant = dict(snapshot, available_at="2025-03-15T12:59:59+00:00")
        current_race = dict(snapshot, race_date="2025-03-16")
        after_cutoff = dict(snapshot, available_at="2025-03-15T13:00:00+00:00")
        self.assertEqual(self.get_features([same_instant, current_race, after_cutoff]),
                         self.get_features([]))
        got = self.get_features([snapshot])
        self.assertAlmostEqual(got[2], 2 / 7)
        self.assertAlmostEqual(got[4], 2 / 8)

    def test_team_changes_and_season_reset(self):
        snapshot = dict(year=2024, race_date="2024-12-01",
                        available_at="2024-12-01T19:00:00+00:00", participants=["830"],
                        podium=["830"], podium_teams=["131"])
        got = self.get_features([snapshot], team="6")
        self.assertAlmostEqual(got[2], 2 / 7)
        self.assertAlmostEqual(got[4], 1 / 6)
        self.assertEqual(got[5], 0)
        self.assertEqual(self.get_features([])[3], 0)

    def test_same_day_needs_actual_start_evidence(self):
        race = {"date": "2024-11-03"}
        index = {"provisional_qualifying": [{"published": "03.11.24 13:36 CET",
                                             "archive_sort_key": None}]}
        q = {"published_local": "2024-11-03T10:31:00-03:00"}
        zone = ZoneInfo("America/Sao_Paulo")
        self.assertIsNone(cutoff(race, index, q, zone, None)[0])
        earlier = {"date": "2024-11-03", "lower_bound": "10:00:00"}
        self.assertIsNone(cutoff(race, index, q, zone, earlier)[0])
        later = {"date": "2024-11-03", "lower_bound": "12:49:48"}
        self.assertEqual(cutoff(race, index, q, zone, later)[0].isoformat(), q["published_local"])

    def test_archive_cet_label_follows_summer_offset(self):
        stamp = archive_stamp({"published": "13.04.19 12:58 CET", "archive_sort_key": 1555153119})
        self.assertEqual(stamp.astimezone(ZoneInfo("Asia/Shanghai")).hour, 18)


class ArtifactTests(unittest.TestCase):
    def test_raw_integrity_and_race_boundaries(self):
        self.assertEqual(len(verify_inputs()), 7)
        events = load_json("evidence/event_facts.json")
        self.assertEqual(len({event["race_id"] for event in events}), 152)
        for group, seasons in (("train", {2019, 2020, 2021}),
                               ("validation", {2022, 2023}), ("test", {2024, 2025})):
            for event in selected_events(events, group):
                self.assertIn(event["year"], seasons)
                self.assertEqual(len(set(event["actual"])), 3)
                ids = [row["driver_id"] for row in event["roster"]]
                self.assertEqual(len(set(ids)), len(ids))
                for row in event["roster"]:
                    self.assertEqual(row["rank"] is not None, row["status"] == "ranked")

    def test_fixed_ties_and_reference_selection(self):
        rows = [dict(driver_id=str(i), rank=rank, features=(0.5, 1.0))
                for i, rank in ((8, 2), (3, 3), (10, 1), (12, None), (6, 2))]
        model = dict(intercept=0, columns=[0], mean=[0], scale=[1], coefficients=[0])
        scored, reference = selections(rows, model)
        self.assertEqual([row["driver_id"] for row, _ in scored[:3]], ["10", "6", "8"])
        self.assertEqual([row["driver_id"] for row in reference], ["10", "6", "8"])
        with self.assertRaises(ValueError):
            selections(rows + [rows[0]], model)

    def test_training_standardization_and_metrics(self):
        rows = [dict(features=(0.5, 1), actual=0), dict(features=(1, 1), actual=1)]
        model = fit(rows, CANDIDATES[0])
        self.assertEqual(model["mean"], [0.75, 1.0])
        self.assertEqual(model["scale"], [0.25, 1.0])
        event = dict(race_id="1", year=2025, round=1, race="Unit test",
                     actual=["1", "3", "7"], cutoff="2025-03-15T23:59:59+11:00",
                     race_date="2025-03-16", roster=[
                         dict(driver_id=str(i), status="ranked", rank=i, constructor_id="6")
                         for i in range(1, 6)])
        ranks, rows, summary = evaluate([event], [], model)
        self.assertEqual(ranks[0]["reference_hits"], 2)
        self.assertEqual(len(rows), 5)
        self.assertTrue(math.isfinite(summary["log_loss"]))
        self.assertTrue(0 <= summary["brier"] <= 1)

    def test_cli_disallows_fit_period_and_excluded_events(self):
        frozen = dict(train_years=[2019, 2021], trained_through="2021-10-10")
        for event in (dict(year=2021, exclusions=[]), dict(year=2023, exclusions=["Unverified"])):
            with self.assertRaises(ValueError):
                eligible_for_inference(event, frozen)


if __name__ == "__main__":
    unittest.main()
