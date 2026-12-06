# Pre-test analysis specification

Recorded on 2 December 2026 in Europe/Rome, before model fitting or inspection of held-out predictive performance. The unit of selection and evaluation is a Grand Prix. Seasons 2019–2021 train, 2022–2023 validate, and 2024–2025 test. At least one included race in each split is required for model evaluation. Coverage is audited independently of prediction quality.

## Information set and outcome

Use the FIA index and first final Grand Prix qualifying document, retaining the drivers and positions established by that snapshot. Use the end of the actual qualifying day in the circuit's local time when publication occurred that day and the race was later. If qualifying and race share a local day, or publication was after qualifying day, require a recorded publication time and evidence that it preceded actual race start. Use the local date of the archived FIA provisional classification as evidence of actual qualifying completion, and corroborate publication with the printed final-document issue time. Interpret the archive clock as Paris civil time, checked against Unix keys when present and the printed local issue times. Use visible minute precision where publication is only recorded by minute. In exceptional cases use the documented actual race start or a conservative lower bound derived from FIA first-lap timing. A scheduled start alone cannot resolve the exceptional cases. Where evidence is incomplete, exclude the race and record the reason. Later grid penalties and final starting grids are outside the feature set. Compare the raw qualifying table to the resulting snapshot and use the official snapshot if they differ.

Keep classified drivers as candidates. Keep named unclassified or disqualified qualifying drivers with a null classification rank, since they may still be admitted to the race. Omit an explicit pre-cutoff withdrawal or unavailability when shown in the snapshot. An eventual withdrawal after cutoff stays in the prediction pool. Never fill in a rank from race results. Exclude an event if a qualifying identity cannot be established, fewer than three drivers have an official rank, or the target fails the podium check. A valid actual podium member outside an otherwise qualified cutoff roster counts as an automatic miss and is logged. A dated FIA decision granting a named driver permission to start with no qualifying lap may establish a null-rank entrant absent from the printed timing table. An unmatched retrospective row alone cannot establish that entrant's status. Preserve distinctions among no time, unclassified, withdrawal, disqualification and absent records in the evidence where supported.

The target is membership of the official classified race positions 1–3, using the supplied result `position` field with official checks for version discrepancies where possible. If official superseding evidence establishes a different podium, use it and document the correction outside the raw file. Race order and race results are used for targets and lagged features only.

## Fields and feature transformations

| Field | Role and definition |
|---|---|
| `race_id`, `year`, `round`, `race_date` | Stable race key, split season, event order and local race date |
| `cutoff` | Offset-aware local prediction snapshot derived from FIA evidence |
| `driver_id`, `constructor_id` | Stable join keys from the supplied dimension tables; identifiers are never numeric model inputs |
| `rank`, `qualifying_status` | FIA rank or null and label from the qualifying snapshot |
| `qualifying_quality` | (1/\sqrt{rank}) for ranked drivers, otherwise 0 |
| `has_classification_rank` | 1 for an FIA rank, otherwise 0 |
| `driver_recent_rate` | (first-final podium memberships + 1) / (appearances + 6) over the last five verified race appearances since 2019, spanning seasons and team moves |
| `driver_history_fraction` | Number of those appearances divided by five |
| `team_season_rate` | (first-final podium seats earned by current constructor + 1) / (twice the number of verified earlier races that season + 6). An absent constructor earns zero seats |
| `team_history_fraction` | Number of verified earlier races in that season divided by 25 |
| `actual` | Binary official podium target for an individual candidate |

Only completed races with a usable FIA race snapshot published strictly before the prediction cutoff and an earlier local race date enter history. Use podiums as published in the first final snapshot and do not retroactively modify this feature if a later document alters that race. Appearances are drivers named as classified or as having started in the snapshot, including explicit retirements and post-start disqualifications where established. A positive official lap count or a raw positive lap count corroborating an FIA-listed driver can establish participation. Retrospective rows without an FIA match supply no history. Limit history to the candidate years, even if a race is ineligible for scoring because qualifying evidence failed. No pre-2019 rows are used. The first event has empty history and prior rates of 1/6. A substitute uses their own driver history and the current constructor's history. A constructor ID change starts a separate series, with no cross-ID pooling. Team features reset each season. Later test races may use known earlier test results through this fixed recipe. This is sequential inference.

## Reference, candidate search and freeze

Reference selects the first three qualifying ranks. Predictive candidates are driver-level logistic regressions. Use the two qualifying features with L2 penalty 0.02, and use all six features with L2 penalties 0.005 and 0.05. Minimize mean binary log loss plus half the penalty times the sum of squared slopes. Do not penalize the intercept. Fit feature means and population standard deviations on training rows only, replacing a zero deviation with one. Start weights at zero and use 1,200 full-batch gradient steps of size 0.5. No imputation, data-dependent hyperparameter search, post-fit recalibration, or training-plus-validation refit. Select by greatest total validation podium hits, then lowest validation Brier score, then the candidate order listed above. Freeze coefficients, training preprocessing, code, evidence and this specification before evaluating the held-out split. For equal scores sort by qualifying rank (null last), then numeric stable driver ID. Reference ties use stable driver ID.

## Evaluation

Select exactly three distinct drivers and require three distinct actual podium members for every scored race. Report both methods' memberships and hits per race, total hits, mean hits, and count and fraction with three hits. Calculate driver-row Brier score and binary log loss for candidate-roster probabilities from the model. Clip only for log loss, to [1e-15, 1−1e-15]. Report population and denominator used. Independent marginal scores need not sum to three and do not describe the probability of a joint podium. The reference yields a deterministic top-three set. Race-level results are paired, descriptive, and affected by competition, repeated drivers and teams, and calendar/era effects. No causal inference or row-independent significance tests.

## Evidence recovery amendment recorded before fitting

The direct archive supplied event indexes, followed by HTTP 429 on most later PDFs. A bounded search of pre-existing public index copies recovered some exact FIA documents. Recovery targeted the season-ending Abu Dhabi fixtures and rounds 1, 5, 9, 13, 17 and 21 in 2022–2025, plus the 2025 Bahrain and Abu Dhabi sheets already identified during discovery. The associated first-final race sheets or the preceding rounds were checked in a separate bounded lookup for available outcome or history evidence. The index match must point to the exact FIA classification URL and carry a matching document time and interpretable rows. Only successful reconciliations enter the primary sample. Source coverage determined the subset before fitting. Treat any resulting holdout estimate as partial and sensitive to archive coverage.
