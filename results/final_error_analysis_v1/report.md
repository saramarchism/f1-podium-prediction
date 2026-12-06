# Fixed-test prediction error analysis

Generator: `src/80_describe_fixed_test_errors.py`. This is a post-hoc description of the existing consumed test, not another model evaluation, a fresh-session audit or a new human check. No fitting, inference, threshold search, source admission or exclusion occurs.

## Definitions and verification

A hit is a selected driver who belongs to the actual podium. A miss is an actual podium driver not selected; a false positive is a selected driver outside the actual podium. Complete membership means all three correct, irrespective of finishing order. Driver identities join on raceId/driverId; names are display metadata.

Both tables have the same unique driver keys and targets. Every GP has three selected drivers and three targets. Row-level error labels, every GP count, aggregate membership metrics, Brier and clipped log loss agree with frozen script70 outputs (floating-point tolerance 1e-12). The existing test manifest hashes are checked before and after generation. This does not re-audit the sporting sources.

| Measure | Momentum | Qualifying reference |
|---|---:|---:|
| Correct memberships / 144 | 101 | 99 |
| Mean hits / GP | 2.104167 | 2.062500 |
| Complete membership / 48 GP | 15 | 12 |
| Complete share | 31.25% | 25.00% |
| Brier (lower is better) | 0.06598104 | 0.06679893 |
| Log loss (lower is better) | 0.22007585 | 0.23387686 |

## How often does the whole prediction fail?

| Correct members in a GP | Momentum GP | Reference GP |
|---|---:|---:|
| 0 | 1 | 1 |
| 1 | 8 | 7 |
| 2 | 24 | 28 |
| 3 | 15 | 12 |

The momentum model has 43 misses and 43 false positives. Their equality follows from selecting three drivers against three actual podium members; they are paired selection errors, not independent mistakes. Correct non-podium rows are not headline evidence because most entrants do not reach the podium.

## Season comparison

| Season | Momentum hits | Reference hits | Momentum complete GP | Reference complete GP |
|---|---:|---:|---:|---:|
| 2024 | 47 | 45 | 6 | 4 |
| 2025 | 54 | 54 | 9 | 8 |

## All races with a changed membership-hit count

These are all positive and negative count differences, not a selection of favourable examples. Equal hit counts can still conceal different selected drivers. Full selections and all 48 GP are in `per_race.csv`.

| Season / GP (raceId) | Model / reference hits | Missed by momentum | False positives from momentum |
|---|---:|---|---|
| 2024 Japanese Grand Prix (1124) | 3 / 2 | None | None |
| 2024 Emilia Romagna Grand Prix (1127) | 3 / 2 | None | None |
| 2024 Monaco Grand Prix (1128) | 2 / 3 | Oscar Piastri | Max Verstappen |
| 2024 Spanish Grand Prix (1130) | 2 / 3 | Lewis Hamilton | Charles Leclerc |
| 2024 Italian Grand Prix (1136) | 3 / 2 | None | None |
| 2024 Singapore Grand Prix (1138) | 3 / 2 | None | None |
| 2025 Bahrain Grand Prix (1148) | 3 / 2 | None | None |
| 2025 Miami Grand Prix (1150) | 2 / 1 | George Russell | Max Verstappen |
| 2025 Emilia Romagna Grand Prix (1151) | 3 / 2 | None | None |
| 2025 Azerbaijan Grand Prix (1161) | 1 / 2 | Carlos Sainz; George Russell | Lando Norris; Oscar Piastri |
| 2025 United States Grand Prix (1163) | 2 / 3 | Charles Leclerc | Oscar Piastri |
| 2025 São Paulo Grand Prix (1165) | 1 / 2 | Max Verstappen; Andrea Kimi Antonelli | Charles Leclerc; Oscar Piastri |

## Lowest-hit GP

All GP tied for the lowest observed momentum hit count are shown. This is a descriptive selection made after seeing the fixed test results, not a prespecified subgroup or evidence of its cause.

- **2024 São Paulo Grand Prix (1141): 0/3 hits.** Selected: Charles Leclerc; Lando Norris; George Russell. Actual membership: Max Verstappen; Esteban Ocon; Pierre Gasly. Reference: 0/3.

## Probability errors

Membership picks use a relative ranking; a selected driver need not have probability above 0.5. Brier and log loss assess all driver probabilities, while hit counts assess only the three selected members. They can favour different models on a particular race or season. Independent driver probabilities need not sum to three.

The following are the three highest-probability false positives and the three lowest-probability missed members. These are post-hoc examples, not proof of systematic bias. All 86 pick errors, including the reference probabilities and decisions, are retained in `membership_errors.csv`.

| Season / GP | Driver | Error | Momentum probability | Reference probability | Reference selected |
|---|---|---|---:|---:|---:|
| 2024 Australian Grand Prix | Max Verstappen | false_positive | 0.9339 | 0.7258 | 1 |
| 2025 Las Vegas Grand Prix | Lando Norris | false_positive | 0.8640 | 0.7258 | 1 |
| 2024 Australian Grand Prix | Sergio Pérez | false_positive | 0.8324 | 0.4945 | 1 |
| 2025 British Grand Prix | Nico Hülkenberg | missed_podium | 0.0013 | 0.0003 | 0 |
| 2024 São Paulo Grand Prix | Pierre Gasly | missed_podium | 0.0031 | 0.0025 | 0 |
| 2025 Las Vegas Grand Prix | Andrea Kimi Antonelli | missed_podium | 0.0069 | 0.0009 | 0 |

## Interpretation and boundaries

The advantage is two additional correct memberships across 48 GP, not two additional complete podiums; complete podiums increase by three. Seven GP improve, five worsen and 36 have equal hit counts. Both seasons contain 24 GP; the net membership gain occurs in 2024, while 2025 membership totals are equal. Probability scores and complete-membership counts provide additional, distinct comparisons.

This small descriptive advantage does not establish statistical superiority or future accuracy. No confidence interval, significance test or formal calibration analysis is claimed. Only two test seasons are available and GP share drivers, teams and changing competitive conditions; treating 958 driver rows as independent trials would be misleading.

Weather, tyre decisions, incidents, reliability, engine upgrades and team intent were not independently investigated for these errors. The outputs establish who was missed, not why. Momentum is observed recent performance, not a direct measurement of an engine change or a causal strategy effect. Source-policy limits, missing ranks, cold starts and selection exclusions remain applicable.

Both models were fitted on the same 99 development GP before this consumed test. Earlier test-period results can supply already-published history for later GP without parameter refitting. No error described here permits retuning, outcome-driven exclusions or relabelling a new test. Experimental future forecasts are separate and have no demonstrated prospective accuracy.

Sara’s Excel membership check is already complete and documented in `docs/manual_checks_sara.md`; older pending-check statements in immutable script70 outputs describe their creation time. This scripted review does not replace her work or establish a fresh autonomous analysis.
