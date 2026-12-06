# Verified momentum features — v1

Generator: src/66_build_verified_momentum.py.

2938 rows / 147 prediction GP retained. Full calendar: 152 GP; prior history: 151 GP. No merge drops, filters or split changes.

Driver: last five recorded prior participations, crossing seasons within the 2019 boundary. Team: last five prior GP in the current season, plus season-to-date podium share. Stable constructor IDs are used; a new constructor identity starts without inherited team history. This describes recent results, not engine quality or strategic intent.

Every contributing GP is earlier by season/round and its conservative publication time is no later than prediction cutoff. NC/DQ/DNS ranks remain missing. Each team GP has equal weight; a GP with no classified team driver is omitted only from the classified-finish mean, with missingness rates/counts retained.

All 2938 rows passed direct-history arithmetic, population and teammate consistency checks. Cold starts: 19 driver rows and 120 team rows. Missing means remain missing; imputation belongs to train-only model fitting.

The input-only feature table includes test-period predictors for sequential historical forecasting, but no podium labels or test predictions/metrics. Prior test-period GP results may inform later GP once published; the model is not retrained on test outcomes. Source-stage final_model_eligible flags are retained as historical metadata; momentum_verified marks this separate feature stage.

Source limitations from historical v1 carry forward, including four explicitly provisional value routes and the dated FIA report route. Provenance is excluded from estimator features. Spot-check examples are supplied for Sara to recompute; no human verification is claimed.

Artifacts: data/derived/2019_2025_momentum_features_v1.csv; results/momentum_features_v1_summary.json; results/momentum_features_v1_spot_checks.csv. Next: validation-only model comparison.
