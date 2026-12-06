# Model and momentum

The current interface/documentation is the English agent release (`src/prediction_agent.py`, entry points75/76, `web/en/`, `docs/agent_user_guide.md`). This is a presentation-language version, not a change to the model, feature definitions or consumed-test results. Original agent v1 is preserved privately; historical modelling reports below remain English source-stage records.

## Final bounded search and evaluation — v2

Sara authorised one limited improvement cycle before opening test. `data/model_spec_momentum_v2.json` was saved before that search: seven configurations, two original-training-only expanding-season folds, and at most one new validation challenger. Logistic C=0.1/1/10 and four shallow histogram boosting configurations were compared. The best internal challenger failed the stated validation gate; original C=1 with unchanged qualifying+driver+team features was retained. No further search followed. Reports and exact results: script 69 / `results/model_search_v2/report.md` and `summary.json`.

After selecting the fixed configuration, both selected predictor and qualifying-only reference were refitted on the same 99 development GP / 1,980 rows (2019–2023), as predeclared. This uses validation labels for the final fit after selection; no test outcomes enter fitting. Both artifacts and script 70's exact evaluation code were frozen in `data/freezes/2019_2025_final_model_v2.json` before test scoring.

The fixed-model final test is now complete and consumed: `results/final_test_v2/report.md` / `summary.json`, generator 70; immutable outputs `data/freezes/2019_2025_final_test_v2.json`. No further model selection may use it. The gain is small and GP are dependent, so results do not prove general superiority. Predictions were generated before label join; no estimator fit occurs in evaluation. Prior published test GP may inform subsequent test GP without test retraining. Human recomputation and the personal reflection remain pending. Earlier sections describe v1 and initial stages rather than current missing work.

## Preserved completed v1 stage

Real source verification is closed in historical v1. `src/verified_momentum.py` verifies both source freezes, checks canonical per-GP payload hashes, certification, metadata and calendar consistency, and imports `ResultVersion` objects. Script 66 builds the real input-only feature table, checks all rows directly against prior history and freezes it separately; script 67 compares fixed variants on validation and freezes the chosen model. Current reports: `results/momentum_features_v1_report.md` and `results/momentum_comparison_v1/report.md`. Earlier sections below retain the rationale and synthetic-engine contract from before source completion; real momentum is no longer blocked.

The four variants are qualifying only, qualifying + driver form, qualifying + team form, and qualifying + both. Each uses logistic regression C=1, max_iter=2000, seed=42, with training-only median imputation and standard scaling. These fixed specifications and a selection rule were recorded in `data/model_spec_momentum_v1.json` before the run. `src/momentum_model.py` contains the exact numeric feature allowlists; identifiers and audit metadata are excluded. The selected combined model, with the original training-only fit, is pinned before final-test use. No hyperparameter search or validation refit took place. Comparison counts, metrics and library version are generated in `results/momentum_comparison_v1/summary.json`.

All prediction rows survive. Earlier test-period results can supply later test-period historical predictors once public; this is sequential forecasting with a fixed model, not test-outcome retraining. The feature build does not inspect target labels, and development loading skips test labels. All test performance remains unevaluated. Team momentum measures recent results rather than engine performance or offensive/defensive strategic intent. New constructor IDs start without inherited history.

`src/68_analyze_momentum_validation.py` lists actual and predicted driver names, misses and false positives for each validation GP. Those errors are descriptive; no weather/strategy explanation is invented. Human recomputation is still pending. Final-test evaluation and assignment process checks remain next; the personal reflection stays deferred.

## Earlier baseline setup while FIA collection was paused

The frozen v3 qualifying inputs and podium labels already support a qualifying-only baseline. Its fixed specification is logistic regression with qualifying position and its missingness indicator. Historical-result certification is irrelevant to this particular model because no historical predictor enters it. The enhanced momentum model still needs the historical audit to finish.

Run the current baseline:

```sh
.venv/bin/python src/54_train_qualifying_baseline.py
```

The existing chronological split is retained. The loader skips test rows before accessing/converting their labels, fits preprocessing and the model on training only, then scores validation. It does not generate test predictions. Model columns are explicitly allowed; extra outcome, provenance, grid or identity columns cannot enter preprocessing. The v3 selection manifest is immutable and records its closure-time state, including that model performance had not yet been assessed at that milestone. This later development run does not rewrite it.

Outputs and exact counts are in `results/qualifying_baseline_v3/summary.json` and `report.md`; the saved predictor is `models/qualifying_baseline_v3.joblib`. File/code hashes, installed scikit-learn version and fixed parameters are recorded. The three highest model scores are podium membership picks, not a forecast of the exact first/second/third order. Independent driver probabilities need not sum to three. A simple qualifying-only model is expected to resemble the reference that chooses the first three qualifiers; the comparison tests whether additional information later adds value.

## Momentum contract

`src/momentum.py` is implemented and tested with synthetic scenarios. It has not been run as a certified feature builder on the real unresolved historical data. It requires an explicit full calendar and result-version objects supplied by a future source-verified importer. A syntactically valid hash or a passing synthetic test is not independent certification of real rows; the importer must bind each version to the audited native evidence and certify complete population/status handling.

| Feature | Definition |
|---|---|
| Driver recent form | Last five available, verified prior result observations for the same stable driver ID; can cross seasons within the supplied history scope. |
| Driver mean classified finish | Mean of explicitly numeric FIA classified ranks among those observations; NC/DQ/DNS retain missing ranks. |
| Driver podium rate | Podium memberships divided by the number of those historical observations. |
| Driver unclassified rate | Share of historical observations without a numeric classified rank; includes NC/DQ/DNS when present as verified rows. |
| Driver history counts | Counts of all observations and of observations with numeric ranks; missing means are never silently presented as zero. |
| Team recent form | Last five prior GP for the current constructor ID in the current season. Both teammates receive the same prior team features. |
| Team recent mean classified finish | Mean of the per-GP mean classified ranks. Each GP has equal weight; a GP with no classified team driver contributes missing to this particular mean. |
| Team podium/unclassified rates | Mean of the per-GP driver shares, with equal GP weighting. Counts report GP, classified GP and observed entries. |
| Team season momentum | Season-to-date mean of per-GP podium shares, reset at the first event of every year. |
| Provenance | Exact contributing race IDs, version IDs and latest publication, kept outside learned feature columns. |

At each prediction cutoff, the engine considers only earlier season/round keys and selects the latest historical version published by that cutoff. A known later version published before the cutoff but still uncertified blocks the build; the engine cannot quietly revert to an older certified version. Revisions published after the cutoff cannot affect that prediction. Events excluded as prediction examples remain in the history calendar.

A missing prior GP blocks feature construction rather than being silently skipped. First-event or new-driver histories have explicit zero counts and missing means. Team history resets every season, even if a constructor ID remains unchanged. Current-race outcomes cannot affect current features, even if incorrectly supplied with an early publication timestamp. Duplicate drivers, ambiguous versions and inconsistent rank/status records are rejected.

No unverified raw history was imported into a real momentum dataset. Before connecting it, close the remaining source/version/population exceptions and document treatment of withdrawals absent from the native race table. Fit any later imputation on training only. Do not select or exclude GP using the new validation errors.

## Meaningful checks

The suite covers season resets, shared teammate history, driver cold starts, five GP versus ten teammate rows, NC ranks, missing GP, later amendments, uncertified new versions, duplicate version timestamps, and contribution from excluded prediction events. Baseline tests cover feature injection, train-only preprocessing, deterministic ties, mixed ISO timestamp precision and test-label exclusion. Logs: `logs/model_preparation_tests.txt`.

The next modelling step is to connect verified historical versions to this tested engine, then compare the enhanced model against this fixed baseline on the same validation GP. Keep the final test untouched until the feature/model choices are fixed. Error analysis and README can be developed meanwhile; Sara's personal reflection remains deferred.
