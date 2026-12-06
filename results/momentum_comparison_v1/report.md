# Qualifying and momentum: validation comparison

Generator: src/67_compare_momentum_models.py.

Train: 56 GP / 1120 rows. Validation: 43 GP / 860 rows. Final test: skipped, no performance inspected.

Four fixed logistic regressions, C=1, seed=42, train-only median imputation and scaling. No driver/team ID, grid, same-race result, weather, strategy or publication metadata enters the estimator. Features and selection rule were written before this run in data/model_spec_momentum_v1.json. No hyperparameter search.

| Inputs | Mean podium hits / 3 | Exact membership | Brier | Log loss |
|---|---:|---:|---:|---:|
| qualifying | 1.884 | 14.0% | 0.0773 | 0.2566 |
| qualifying_driver | 1.930 | 14.0% | 0.0710 | 0.2290 |
| qualifying_team | 1.977 | 20.9% | 0.0705 | 0.2272 |
| qualifying_driver_team | 2.023 | 25.6% | 0.0701 | 0.2242 |

Selected by the declared rule: **qualifying_driver_team**. Mean membership hits difference from qualifying only: +0.140 per GP.

The first row reproduces the saved qualifying baseline probabilities within 1e-12. Each model picks three unique drivers per GP; this is membership, not exact finishing order. Driver probabilities are independently estimated and need not sum to three.

Selected-model validation errors: {'hits': 87, 'false_positives': 42, 'missed_podium_drivers': 42}. Detailed predictions and per-GP errors are alongside this report. These are sports-prediction errors; their causes have not been independently established. They do not justify changing source admission.

Validation is used to choose among these four variants, so it is optimistic as an accuracy estimate of the selected model. GP share teams/drivers; rows are not independent. Source limitations and cold starts from the feature report remain. The limited historical window and changes in team performance constrain generalisation. Momentum is an association with past results, not a measured engine or strategy effect.

Model selection, code, feature freeze, artifacts and validation outputs are pinned in data/freezes/2019_2025_model_selection_v1.json before final-test use. The selected model is retained with its training-only fit; no validation or test refit. Human metric recomputation and the personal reflection remain pending.
