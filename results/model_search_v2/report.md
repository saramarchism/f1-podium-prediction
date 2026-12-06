# Bounded model improvement before final test

Generator: src/69_bounded_model_search.py.

Sara requested one limited improvement cycle before test. The complete specification was saved in data/model_spec_momentum_v2.json before searching. Existing v1 freezes are preserved. No new features, source repairs, race exclusions or cutoff changes.

Seven configurations: three regularisation strengths for logistic regression and four shallow histogram gradient boosting configurations. Internal expanding season folds: 2019 → 2020 and 2019–2020 → 2021. All drivers of a GP stay together. Every imputer/scaler is fitted only on its fold training rows. Boosting early stopping is disabled to avoid an implicit random holdout. The pooled primary metric weights GP equally, with Brier and candidate order as tie breakers. Folds share historical structure and are not independent replications.

| Configuration | Internal mean hits / 3 | Brier | Log loss |
|---|---:|---:|---:|
| logistic_C0.1 | 1.944 | 0.0756 | 0.2514 |
| logistic_C1 | 2.083 | 0.0750 | 0.2571 |
| logistic_C10 | 2.083 | 0.0767 | 0.2779 |
| hist_leaves3_min40 | 2.083 | 0.0698 | 0.2475 |
| hist_leaves3_min80 | 1.972 | 0.0711 | 0.2508 |
| hist_leaves7_min40 | 2.000 | 0.0732 | 0.2696 |
| hist_leaves7_min80 | 1.944 | 0.0737 | 0.2605 |

Internal winner: **hist_leaves3_min40**. New validation challenger evaluations: 1. Challenger accepted: False. Final fixed configuration: **logistic_C1**.

Validation mean hits / Brier — candidate: 1.953 / 0.0702; incumbent: 2.023 / 0.0701. Only this comparison was allowed; no alternative candidate is tried if it fails.

After fixing the configuration, selected model and qualifying-only reference were refitted on the same 99 GP / 1980 development rows (2019–2023). This uses validation labels for the final fit only after selection; test remains untouched. Final test estimates this refitted predictor, rather than the earlier 56-GP fitted model.

No further model selection is allowed after opening test. Training data remain small in independent GP terms and the engine/regulation changes are represented only indirectly by results and team season resets. Improved internal CV or validation cannot guarantee final-test improvement. Sequential prior-race predictors are retained with no test retraining.

Final model and reference, exact features, specification, source freezes and scoring code are bound in data/freezes/2019_2025_final_model_v2.json before test evaluation.
