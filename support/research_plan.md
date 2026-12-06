# Research plan — Sara

## Question and hypothesis

Does adding recent driver results and current-season constructor momentum to qualifying position improve prediction of Grand Prix podium membership over a fitted qualifying-only reference?

The expectation is that recent competitive performance adds useful information beyond a single qualifying session. The hypothesis would not be supported on the chosen headline metric if the frozen enhanced model achieved no higher mean podium-membership hits than the reference on the held-out GP. Even a small positive difference is not proof of general superiority or causality.

## Population, timing and target

The audited study covers 2019–2025. Of 152 calendar GP, 147 are prediction examples (2,938 driver rows); five are excluded because the required qualifying evidence was not established. Exclusions were fixed independently of predictive performance. The separate historical record covers 151 earlier GP /3,018 observations, including those five events.

The target is one for each actual podium member and zero otherwise, stored separately from input-only rows. Each forecast selects three entrants. The cutoff is the actual qualifying-day end in circuit local time when the first final FIA classification is already available. Documented exceptions use the first-final publication after midnight or on a shared qualifying/race day, always before the actual race start. Publication uncertainty is not repaired with a guessed timestamp. [Original cutoff policy](../data/cutoff_policy_2026_12_01.json).

## Predictors and development

Qualifying rank and a missing-rank indicator are combined with five driver and eight team historical statistics. Driver form uses the last five recorded prior entries, potentially crossing seasons within the data window. Team recent form uses the last five prior team GP of the current season; season momentum resets each year. NC/DQ/DNS ranks remain missing. Stable IDs identify entrants and teams; identity, current-race outcome, pit stops, final grid and realised weather are not learned features.

The initial chronological partitions are 56 training GP (2019–2021), 43 validation GP (2022–2023) and 48 test GP (2024–2025). A fixed four-variant comparison and one bounded search preceded the test. The bounded search considered seven configurations using original-training chronological folds and one validation challenger, then stopped under the recorded gate. The challenger failed; logistic C=1 was retained. Both final models were fitted on the same 99 development GP /1,980 rows before the test. Median imputation and standardisation were fitted within each permitted fitting population. [Search specification](../data/model_spec_momentum_v2.json), [search report](../results/model_search_v2/report.md).

## Evaluation and finding

The primary measure is mean members correctly selected per GP; secondary measures are complete three-member podium share, Brier score and log loss. The fixed test produced 101 versus 99 correct memberships out of 144 and 15 versus 12 complete podiums across 48 GP. Seven GP improved, five worsened and 36 tied. The modest descriptive gain is limited to this evaluation; no significance, formal calibration or established future-accuracy claim is made. The test is consumed and cannot guide another model search.

Earlier completed test-era races can legitimately supply later forecasts' lagged history when available by cutoff, without parameter refitting. This is sequential forecasting, not independent observations or training on the current target.

## Process and verification

The guided work includes Sara's methodological interventions and source/Excel checks. A separate autonomous project started from the same raw inputs with external-source access; its coverage and decisions differ, so the [retrospective comparison](docs/guided_autonomous_comparison.md) does not isolate a causal effect of guidance. The [fresh-session audit](../results/independent_code_audit_v1/report.md) checked stored metrics and scientific paths, and found the subsequently corrected cache defect. [Verification](docs/verification.md) records clean execution, corruption guards, feature reconstruction and frozen replay checks.

## Scope and limitations

Four historical routes use corroborated provisional values; Britain 2021 uses a dated-report route with weaker first-posting evidence. Source omissions, five example exclusions, missing ranks and cold starts remain disclosed. Momentum is not a direct measure of engine changes or team strategy. Weather and strategy were considered but were not admitted as verified model inputs. The separate experimental API section has structural checks and weaker provenance, not demonstrated future accuracy. [Data dictionary](data_dictionary.md), [source scope](docs/delivery_verification_scope.md), [error analysis](../ERROR_ANALYSIS.md).
