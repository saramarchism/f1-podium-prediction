# Data and source decisions

This is a partial 2019–2025 analysis. I determined eligibility from source coverage, timestamp checks and classification reconciliation before fitting. The archived training, validation and test ranges remain 2019–2021, 2022–2023 and 2024–2025. All files and prose are in English. [Pre-test specification](pre_test_spec.md)

## Raw inputs and joins

The seven raw files matched their recorded SHA-256, byte count and data-row count before any analysis. The revision is `674c2f82601365640fcd9879928365b825291324`. The original bytes remain in `data/raw/`. The verified manifest lists each exact URL, revision and hash. [Input verification](input_verification.json)

| Table | All data rows | Key |
|---|---:|---|
| races | 1,172 | raceId |
| results | 27,722 | resultId |
| qualifying | 11,452 | qualifyId |
| drivers | 885 | driverId |
| constructors | 214 | constructorId |
| circuits | 78 | circuitId |
| pit_stops | 23,014 | raceId, driverId, stop |

The seven primary keys are unique. The audited many-to-one joins from qualifying and results to races, drivers and constructors, races to circuits, and pit stops to races and drivers have zero unmatched keys. In 152 candidate Grand Prix events, the qualifying and race tables have 3,035 and 3,038 rows. An outer one-to-one join on race ID and driver ID gives 3,034 matches, one qualifying-only row and four results-only rows. The matched rows agree on constructor ID. The audit contains all column names, per-column missingness, foreign keys and per-event join counts. Missing values include empty strings and the supplied backslash-N marker. The qualifying date is missing in the supplied races table for all 38 candidate races in 2019–2020. Missing qualifying phase times frequently reflect elimination or no recorded lap. I used no phase times as features and treated blank race positions according to their recorded status rather than assigning a rank. The candidate results have 348 `R`, 15 `W` and 13 `D` entries. Pit-stop data were audited only. [Schema and joins](data_audit.json)

Driver and constructor IDs are the model's entity keys. Car numbers serve only as an event-scoped link to official documents with corroborating surname and entrant. The raw qualifying identities and, where needed, the raw race identities index the stable IDs for these matches. Each resolved identity must appear with corroborating facts in the qualifying source or a dated pre-cutoff FIA decision. The starter, finishing position, grid, sprint results, weather and pit-stop fields of the current race do not enter the feature vector.

## Publication and event timing

- The FIA decision indexes identify provisional and final qualifying documents and separately give web publication times. The exact link, title, version candidates and archive date are in the document index. The latest race-classification entry available in that archive serves as a target check. The earliest reconciled final race document serves as the history snapshot.
- The printed document time is local. The FIA indexes label the display `CET`. Their Unix sort keys where present and the printed local times support interpreting the display as Paris civil time with daylight saving. The archive's visible minute is the publication precision used for the cutoff. The provisional qualifying publication converted to the circuit's zone supplies the actual qualifying-day evidence. In ordinary cases the cutoff is the last representable time of that local day. Some schedule fields are retrospective or stale. The Las Vegas local dates are documented separately.
- Three admitted events needed actual-start evidence. The 2019 Japanese Grand Prix had same-day qualifying and an archive publication at 13:22 JST. The 2021 Bahrain final qualifying classification was published after its qualifying day at 15:31 local on race day. The 2024 São Paulo race used the 10:31 local publication because qualifying moved to race day. FIA first-lap clock data and timing charts establish a conservative lower bound on each actual start. The 2024 São Paulo official chart reflects the actual race after the original start procedure was aborted. The remaining exceptional timing cases were excluded.
- Two archive listings show multiple first-final candidates in 2019. Canada lists document 34 twice, at 18:52 and 18:54 local. I chose the first listing and the two files agree on the qualifying podium ranks. Azerbaijan lists documents 30 and 39. The latter was published the following day. The first roster had an unresolved OCR row, so the race was excluded even though the qualifying top three were readable.

[Document index](../evidence/document_index.json) · [Actual race-start evidence](../evidence/race_start_evidence.json) · [Local race-date decisions](../evidence/local_race_dates.json)

## Status and classification decisions

| Case | Treatment |
|---|---|
| 2019 China | The FIA classified positions 1–18 and showed Antonio Giovinazzi as unclassified, despite his absence in raw qualifying. He enters with a null rank. Alexander Albon is in raw results and absent from the qualifying sheet. There is no verified qualifying rank or separately established candidate row for him in this run. |
| 2021 Monaco | The qualifying sheet and raw qualifying have 19 positions. Mick Schumacher appears in the race results. Charles Leclerc's withdrawal appears in the race results after his pole in the official qualifying snapshot. The model roster keeps Leclerc at pole and has no fabricated rank for Schumacher. |
| 2021 Hungary | Mick Schumacher appears at P20 in raw qualifying and is absent on the verified first-final qualifying sheet. He receives no model row. Race document 61 initially put Sebastian Vettel second. The corrected document 63 agrees with the raw target of Esteban Ocon, Lewis Hamilton and Carlos Sainz. The fixed lagged feature intentionally uses the original published podium, including Vettel. |
| 2024 Azerbaijan | Pierre Gasly's technical disqualification is shown in FIA document 44, which cites decision 42. The candidate is retained with a null rank. The raw table assigns a numeric 20. |
| 2025 Spain | Lance Stroll appears in the qualifying classification and has no raw race row. The roster comes from qualifying and the scoring frame retains him. |
| 2025 São Paulo | FIA decision 46 establishes that Gabriel Bortoleto failed to set a qualifying lap but had permission to race. The document was published on qualifying day. He enters with a null rank. |
| Named unclassified drivers | A null rank is distinct from a missing row. A printed disqualification is recorded as such. Explicit DNF retirement, positive completed laps and DNS are treated separately for the history participation check. A zero-lap unclassified appearance without an explicit retirement remains uncertain. |
| 2021 Belgium | The FIA officially classified 20 cars after one lap and named three classified podium drivers. I retained it under the declared target definition for completed, officially classified events. |

The full event facts preserve raw rank differences, document numbers, extraction status, stable IDs and race-level exclusion reasons. No actual podium member was outside a scored roster. [Event facts](../evidence/event_facts.json)

## Coverage and remaining uncertainty

| Period | Candidate races | Scored or fitted races | Driver rows | Verified history snapshots |
|---|---:|---:|---:|---:|
| 2019 | 21 | 13 | 259 | 8 |
| 2020 | 17 | 15 | 300 | 16 |
| 2021 | 22 | 13 | 258 | 13 |
| 2022 | 22 | 3 | 60 | 2 |
| 2023 | 22 | 2 | 40 | 2 |
| 2024 | 24 | 6 | 120 | 4 |
| 2025 | 24 | 4 | 80 | 3 |
| Total | 152 | 56 | 1,117 | 48 |

Of 96 excluded events, 89 lacked a usable first-final document or a reconciled publication and roster. Three more failed the standalone roster or rank check. Two had an unresolved actual qualifying day. Two needed actual-start corroboration that was missing, one of which also had an unreadable roster. These are mutually exclusive tallies by the combined reasons shown in the event file. Of 1,117 included driver rows, 817 were used for training, 100 for validation and 200 for held-out scoring. The independently sourced 48 history snapshots include races whose qualifying evidence was insufficient for modelling. The history windows run on the verified snapshots, which makes the current-season summaries incomplete and leaves some driver histories extending back across several seasons. No pre-2019 event enters history.

The final holdout is ten races, with 38 test events excluded. The FIA race classification matched the supplied target for three of those ten at freeze. Formula 1's public race results or reports corroborated the other seven after scoring without modifying the frozen outputs. The outcome check cannot close gaps in contemporaneous qualifying or history. [Event-level coverage](../outputs/event_coverage.csv) · [History facts](../evidence/history.json) · [Held-out outcome corroboration](outcome_source_checks.md)

## Access and source limitations

Direct calls collected seven season indexes, the 152 event indexes, and 100 classification PDFs. The completed batch recorded 198 HTTP 429 responses. I discontinued direct requests to the FIA host when I observed the rate limit. The current collector stops at the first new 429 and caches attempts with exact URLs, retrieval times, file sizes and SHA-256 values for successful downloads. Earlier attempts failed through shell DNS, Python certificate validation and malformed document paths. The index-based recovery uses already crawled copies of the exact official filings and records the source page, document number, observed timestamp and extracted facts. Index failure includes incomplete snippets, unavailable pages, malformed extracted rows and failed identity checks. Index records generally lack a byte hash of the underlying PDF. The PDFs and temporary extractions were used locally. The bundle preserves compact facts, hash records and retrieval code for reproducible modelling.

The web renderer reported that the TracingInsights app URL was inaccessible. Automatic approval review also rejected a direct request to that URL because the destination might be the excluded guided project. The request did not execute, and the route was dropped. Search discovery showed incidental third-party titles. The analysis uses the supplied RaceData files, FIA evidence and official Formula 1 outcome corroboration. The separate guided project was not consulted.

[Direct access log](../evidence/access_log.json) · [First TLS failures](../evidence/initial_tls_failures.json) · [Malformed URL failures](../evidence/initial_url_failures.json) · [Search-index classification facts and failed checks](../evidence/indexed_classifications.json)
