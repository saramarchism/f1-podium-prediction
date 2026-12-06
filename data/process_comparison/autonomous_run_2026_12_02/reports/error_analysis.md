# Held-out prediction errors

The freeze selected the L2 0.05 history model after it scored 11 of 15 possible validation hits, versus 10 for the qualifying reference. The held-out sample comprises 10 of the 48 candidate races in 2024–2025. All 10 have three actual podium members and three distinct selections from each method.

| Held-out measure | History model | Top three in qualifying |
|---|---:|---:|
| Total hits out of 30 | 16 | 19 |
| Mean hits per race | 1.60 | 1.90 |
| All three members correct | 1/10 (10%) | 2/10 (20%) |
| Brier score | 0.07614 | — |
| Binary log loss | 0.25917 | — |

The proper scores average 200 driver rows from the ten complete prediction rosters. Log loss uses natural logarithms and clipping to `[1e-15, 1−1e-15]`. The qualifying reference provides a deterministic set. The model's marginal probabilities sum to about 2.60–3.00 per race in this sample. The three highest marginals define the set, and these scores give no joint probability for it. Ties use qualifying rank, then stable numeric driver ID.

## Per-race memberships

Names in the prediction columns are selections. Display order follows each method's ranking, and evaluation uses set membership.

| Race | Actual podium | Model | Qualifying reference | Hits, model / reference |
|---|---|---|---|---:|
| 2024 Bahrain | Verstappen, Pérez, Sainz | Verstappen, Leclerc, Russell | Verstappen, Leclerc, Russell | 1 / 1 |
| 2024 China | Verstappen, Norris, Pérez | Verstappen, Pérez, Leclerc | Verstappen, Pérez, Alonso | 2 / 2 |
| 2024 Canada | Verstappen, Norris, Russell | Russell, Verstappen, Pérez | Russell, Verstappen, Norris | 2 / 3 |
| 2024 Azerbaijan | Piastri, Leclerc, Russell | Leclerc, Piastri, Sainz | Leclerc, Piastri, Sainz | 2 / 2 |
| 2024 São Paulo | Verstappen, Ocon, Gasly | Norris, Russell, Leclerc | Norris, Russell, Tsunoda | 0 / 0 |
| 2024 Abu Dhabi | Norris, Sainz, Leclerc | Norris, Piastri, Verstappen | Norris, Piastri, Sainz | 1 / 2 |
| 2025 Australia | Norris, Verstappen, Russell | Norris, Verstappen, Piastri | Norris, Piastri, Verstappen | 2 / 2 |
| 2025 Spain | Piastri, Norris, Leclerc | Piastri, Norris, Verstappen | Piastri, Norris, Verstappen | 2 / 2 |
| 2025 Belgium | Piastri, Norris, Leclerc | Norris, Piastri, Leclerc | Norris, Piastri, Leclerc | 3 / 3 |
| 2025 São Paulo | Norris, Antonelli, Verstappen | Norris, Piastri, Leclerc | Norris, Antonelli, Leclerc | 1 / 2 |

## Where the model lost a hit

- **2024 Canada.** The model gave Pérez, who qualified 16th, 0.176 and gave Norris, who qualified third, 0.142. Pérez's smoothed driver rate was 0.364 versus Norris's 0.091. The team rate also favored Red Bull over McLaren, 0.375 versus 0.125. Only Japan supplied a verified 2024 history snapshot before this race, so the five-appearance driver windows extended into older seasons. Norris finished second and Pérez retired. [Formula 1 race classification](https://www.formula1.com/en/results/2024/races/1237/canada/race-result)
- **2024 Abu Dhabi.** The model ranked fifth qualifier Verstappen (0.374) above third qualifier Sainz (0.247). Its recorded driver and team rates favored Verstappen. He finished sixth, Sainz finished second, and both methods missed Leclerc, who qualified 14th and finished third. [Formula 1 race classification](https://www.formula1.com/en/results/2024/races/1252/abudhabi/race-result)
- **2025 São Paulo.** The model selected fourth qualifier Piastri (0.435) ahead of second qualifier Antonelli (0.245). The smoothed team rate was 0.500 for McLaren and 0.167 for Mercedes, based on three verified earlier 2025 races. Antonelli finished second and Piastri fifth. Both methods missed Verstappen, who qualified 16th and later started from the pit lane and finished third. The race report establishes the later starting position, which was outside the qualifying snapshot. [Formula 1 race report](https://www.formula1.com/en/latest/article/norris-wins-thrilling-sao-paulo-gp-from-antonelli-as-verstappen-climbs-to-third.4T0Y5xGNn1MOVegzhGTqAx)

At 2024 São Paulo both methods missed all three actual podium members. Verstappen qualified 12th, Ocon fourth and Gasly 15th. The FIA race report records a wet race and an aborted original start. Those race events were outside the cutoff. The report verifies the outcome without establishing what caused the model's misses. [FIA race report](https://www.fia.com/news/f1-vestappen-takes-stunning-sao-paulo-win-p17-grid-alpine-score-double-podium)

The reference gained one hit in each of the three races above and tied the model in seven. The missing evidence reduced the calendar and left long gaps in the history. The held-out races share drivers, constructors and competition for three positions. These results describe the evaluated subset and do not estimate the effect of using recent form on the complete calendar.

## Analysis and tooling errors

| What happened | Detection and correction |
|---|---|
| The default shell request could not resolve the FIA host, and Python's TLS validation then failed for the seven season requests. | The shell exit status and TLS logs showed separate failures. Used system-trusted curl for approved public-source access with TLS verification enabled. |
| The first collector passed old archive links with literal spaces to curl. | The local URL parser rejected 57 URLs before sending a request. Preserved the failure log, encoded URL paths, and reused cached event indexes on the corrected attempt. |
| The collector continued queued requests after the FIA returned 429. | The access log showed 198 responses with HTTP 429. The batch had completed when reviewed. Stopped direct FIA requests and changed the collector to halt queued requests on its first 429. Covered a subset using pre-existing search-index copies of the exact official files. |
| Several scan or search-index layouts lost classifications or confused columns. | Checked row counts, contiguous ranks, car-number plus surname matches and entrant names. A rendered 2019 China sheet confirmed a separate unclassified row. Reconciled supported DNF, DNS and disqualification rows individually. Excluded unreadable qualifying records and discarded incomplete race snapshots for history. |

None of these issues led to changes after the test was run. Subsequent outcome checks served only to corroborate the frozen results. [Outcome source checks](outcome_source_checks.md)
