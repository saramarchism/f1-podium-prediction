# Final test: 2024–2025

Generator: src/70_evaluate_final_test.py.

Frozen configuration: logistic_C1. Both selected model and qualifying-only reference were fitted on 99 development GP / 1980 rows (2019–2023) before test. Test: 48 GP / 958 rows (2024–2025). No test fitting or tuning.

| Predictor | Mean podium hits / 3 | Exact membership | Brier | Log loss |
|---|---:|---:|---:|---:|
| Qualifying only | 2.062 | 25.0% | 0.0668 | 0.2339 |
| Selected momentum model | 2.104 | 31.2% | 0.0660 | 0.2201 |

Membership hits: 101 versus 99 of 144 possible. Full three-member podium: 15 versus 12 GP. These metrics do not measure exact first/second/third ordering. Mean-hit improvement: +0.042 per GP.

Relative to reference: 7 GP improve, 5 worsen, 36 are unchanged. Selected model misses 43 podium drivers and makes 43 false-positive picks. Named errors are in driver_error_details.csv; no weather/strategy/retirement cause is assigned without independent evidence.

| Year | Momentum mean hits | Reference mean hits | GP |
|---|---:|---:|---:|
| 2024 | 1.958 | 1.875 | 24 |
| 2025 | 2.250 | 2.250 | 24 |

The configuration, both fitted artifacts, feature allowlist, source data and this evaluation code were frozen before opening test labels for scoring. Scores are generated first; labels are then joined one-to-one. Independent driver probabilities need not sum to three; top-three membership picks are deterministic.

This is sequential forecasting: a later test GP can use results of earlier test GP only after their verified publication. The model stays fixed throughout 2024–2025. Test is now consumed and may not guide further model selection. A subsequent exploratory change would need a genuinely new future holdout for an independent evaluation.

Limits: only two test seasons, dependent GP sharing teams/drivers, historical source-policy caveats, missing-rank treatment and season-start cold starts. Recent results are predictive associations, not causal engine/strategy measurements. The final model has more fitting data than the earlier validation candidate, so test/validation differences are not solely a period comparison.

Independent human check pending: recompute intersections from driver_error_details.csv, sum hits in each GP and divide by 48; compare with the generated numerator 101. Script output alone is not Sara’s completed verification.
