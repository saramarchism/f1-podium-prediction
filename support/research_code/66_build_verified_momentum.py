"""Build and freeze real, label-free momentum features from two immutable inputs."""
import csv
import json
from collections import Counter
from datetime import datetime
from statistics import mean

from momentum import build_momentum
from verified_momentum import ROOT, HISTORY_FREEZE, INPUT_FREEZE, INPUTS, load_verified, sha

FEATURE_CSV = 'data/derived/2019_2025_momentum_features_v1.csv'
FREEZE = 'data/freezes/2019_2025_momentum_features_v1.json'
SUMMARY = 'results/momentum_features_v1_summary.json'
REPORT = 'results/momentum_features_v1_report.md'
SPOTS = 'results/momentum_features_v1_spot_checks.csv'


def check_features(inputs, calendar, versions, features):
    """Independent direct-history arithmetic and timing checks for every real row."""
    if len(inputs) != len(features):
        raise ValueError('Feature build dropped rows')
    by_id = {v.race_id: v for v in versions}
    team_seen, spots = {}, []
    for row, feat in zip(inputs, features):
        rid, did, tid = row['raceId'], row['driverId'], row['constructorId']
        if (rid, did) != (feat['raceId'], feat['driverId']):
            raise ValueError('Feature key alignment mismatch')
        cutoff = datetime.fromisoformat(row['cutoff_local'])
        used = feat['history_raceIds'].split('|') if feat['history_raceIds'] else []
        for key in used:
            if calendar[key] >= calendar[rid] or by_id[key].published_at > cutoff:
                raise ValueError('Future/current history contribution')
        prior = sorted([k for k in by_id if calendar[k] < calendar[rid]], key=calendar.get)
        driver = [r for key in prior for r in by_id[key].rows if r.driver_id == did][-5:]
        team = [[r for r in by_id[key].rows if r.constructor_id == tid]
                for key in prior if calendar[key][0] == calendar[rid][0]]
        team = [rr for rr in team if rr]
        ranked = [r.position for r in driver if r.position is not None]
        expected = dict(driver_history_count=len(driver),
            driver_recent_mean_classified_finish=mean(ranked) if ranked else None,
            driver_recent_podium_rate=mean(int(r.position is not None and r.position <= 3) for r in driver) if driver else None,
            team_history_gp_count=min(5, len(team)), team_season_gp_count=len(team),
            team_season_podium_rate=mean(sum(r.position is not None and r.position <= 3 for r in rr)/len(rr) for rr in team) if team else None)
        for field, value in expected.items():
            actual = feat[field]
            if (value is None) != (actual is None) or (value is not None and abs(value-actual) > 1e-12):
                raise ValueError('Independent history arithmetic differs: ' + field)
        # All members of the same constructor in a GP must share team features.
        team_values = {k:v for k,v in feat.items() if k.startswith('team_')}
        key = rid, tid
        if key in team_seen and team_seen[key] != team_values:
            raise ValueError('Teammate features differ')
        team_seen[key] = team_values
        # Small traceable examples for a human arithmetic check (not claimed done).
        if did == '830' and calendar[rid] in {(2019,2),(2020,1),(2023,1),(2023,6)}:
            spots.append(dict(raceId=rid, driverId=did, year=calendar[rid][0], round=calendar[rid][1],
                prior_driver_ranks='|'.join(str(r.position) if r.position is not None else r.status for r in driver),
                **expected))
    return spots


def main():
    path = ROOT / FREEZE
    if path.exists():
        manifest = json.loads(path.read_text())
        for file, digest in manifest['source_sha256'].items():
            if sha(file) != digest:
                raise ValueError('Frozen momentum file changed: ' + file)
        print('Momentum feature v1 hashes verified; no overwrite.')
        return
    inputs, calendar, versions = load_verified()
    features = build_momentum(inputs, calendar, versions, window=5)
    spots = check_features(inputs, calendar, versions, features)
    merged = [{**row, **feat, 'momentum_verified': 1, 'feature_version': 'momentum_v1'}
              for row, feat in zip(inputs, features)]
    # The old source-stage flag is preserved; momentum_verified is the new
    # feature-stage status. No old freeze is rewritten to change its flags.
    for file, rows in [(FEATURE_CSV, merged), (SPOTS, spots)]:
        with (ROOT / file).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    summary = dict(generator='src/66_build_verified_momentum.py', feature_version='momentum_v1',
        rows=len(merged), prediction_gp=len({r['raceId'] for r in inputs}), calendar_gp=len(calendar),
        historical_gp=len(versions), by_split=dict(Counter(r['split'] for r in inputs)),
        driver_zero_history_rows=sum(r['driver_history_count']==0 for r in features),
        team_zero_history_rows=sum(r['team_history_gp_count']==0 for r in features),
        team_first_round_rows=sum(calendar[r['raceId']][1]==1 for r in inputs),
        independent_arithmetic_checked_rows=len(features), teammate_checks_passed=True,
        timing_checks_passed=True, test_labels_read=False, test_performance_evaluated=False,
        labels_in_feature_table=False, window=5, driver_history_cross_season=True,
        team_history_resets_every_season=True, selection_or_split_modified=False,
        generated_human_check_examples=len(spots), human_check_completed=False)
    (ROOT / SUMMARY).write_text(json.dumps(summary, indent=2)+'\n')
    report = ['# Verified momentum features — v1', '', 'Generator: src/66_build_verified_momentum.py.', '',
        f"{summary['rows']} rows / {summary['prediction_gp']} prediction GP retained. Full calendar: {len(calendar)} GP; prior history: {len(versions)} GP. No merge drops, filters or split changes.", '',
        'Driver: last five recorded prior participations, crossing seasons within the 2019 boundary. Team: last five prior GP in the current season, plus season-to-date podium share. Stable constructor IDs are used; a new constructor identity starts without inherited team history. This describes recent results, not engine quality or strategic intent.', '',
        'Every contributing GP is earlier by season/round and its conservative publication time is no later than prediction cutoff. NC/DQ/DNS ranks remain missing. Each team GP has equal weight; a GP with no classified team driver is omitted only from the classified-finish mean, with missingness rates/counts retained.', '',
        f"All {len(features)} rows passed direct-history arithmetic, population and teammate consistency checks. Cold starts: {summary['driver_zero_history_rows']} driver rows and {summary['team_zero_history_rows']} team rows. Missing means remain missing; imputation belongs to train-only model fitting.", '',
        'The input-only feature table includes test-period predictors for sequential historical forecasting, but no podium labels or test predictions/metrics. Prior test-period GP results may inform later GP once published; the model is not retrained on test outcomes. Source-stage final_model_eligible flags are retained as historical metadata; momentum_verified marks this separate feature stage.', '',
        'Source limitations from historical v1 carry forward, including four explicitly provisional value routes and the dated FIA report route. Provenance is excluded from estimator features. Spot-check examples are supplied for Sara to recompute; no human verification is claimed.', '',
        'Artifacts: data/derived/2019_2025_momentum_features_v1.csv; results/momentum_features_v1_summary.json; results/momentum_features_v1_spot_checks.csv. Next: validation-only model comparison.']
    (ROOT / REPORT).write_text('\n'.join(report)+'\n')
    files = [HISTORY_FREEZE, INPUT_FREEZE, INPUTS, 'data/raw/races.csv',
        'data/derived/2019_2025_historical_versions_v1.json', 'src/momentum.py',
        'src/verified_momentum.py', 'src/66_build_verified_momentum.py', FEATURE_CSV, SPOTS, SUMMARY, REPORT]
    manifest = dict(feature_version='momentum_v1', feature_csv=FEATURE_CSV, summary=SUMMARY,
        source_sha256={file:sha(file) for file in files}, test_labels_used=False,
        source_history_version='2019_2025_historical_values_v1', source_selection_version='2019_2025_qualifying_podium_v3')
    path.write_text(json.dumps(manifest, indent=2)+'\n')
    (ROOT / 'data/active_features.json').write_text(json.dumps(dict(feature_version='momentum_v1',
        freeze_file=FREEZE, feature_csv=FEATURE_CSV), indent=2)+'\n')
    print(json.dumps(summary, indent=2))
    print(f'Input rows -> one-to-one feature enrichment: {len(inputs)} -> {len(merged)}; zero drops.')


if __name__ == '__main__':
    main()
