# Data dictionary and provenance

## Sources and populations

The seven raw RaceData CSVs retain their original bytes and headers. Source revision, URLs and hashes are in [the input manifest](../results/data_manifest.json); source-specific rights are in [the notices](THIRD_PARTY_NOTICES.md). Raw data can contain publication/version discrepancies; source-verified corrections are stored only in derived tables.

The audited calendar is 2019–2025 (152 GP). Prediction inputs contain147 GP /2,938 driver rows, split56/43/48 GP across 2019–2021 /2022–2023 /2024–2025. The separate labelled core adds441 positive targets. Historical numerical versions cover151 prior GP /3,018 entrant observations. The five excluded prediction examples remain eligible prior history.

## Keys, units and missingness

Raw IDs are publisher identifiers, not measurements. Join by stable race/driver/constructor/circuit IDs with explicit cardinality checks. Car numbers can change; they are not identity keys. Raw backslash-N sentinels (including doubled-backslash variants) denote missing values; a literal N is not automatically missing. Derived numeric blanks retain missingness. NC/DQ/DNS entries have no fabricated classified rank. Time strings are interpreted in their table/session context; raw calendar dates and clocks are not trusted as circuit-local cutoff proof.

`pit_stops.csv` is part of the original seven-file snapshot but is not used as a current-GP predictor. Display names, nationalities, birth dates, URLs, current-GP race outcomes, points, laps and starting grid are not learned predictors. Only the 15 explicitly selected qualifying/momentum columns enter the enhanced model.

## Raw table fields

### `circuits.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `circuitId` | Circuit identifier; joins races to circuits | identifier |
| `circuitRef` | Publisher circuit slug | text |
| `name` | Published entity or event name | text |
| `location` | Circuit city/locality | text |
| `country` | Circuit country | text |
| `lat` | Latitude | decimal degrees |
| `lng` | Longitude | decimal degrees |
| `alt` | Circuit altitude | metres |
| `url` | Publisher reference URL; not evidence of version availability | URL |

### `constructors.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `constructorId` | Stable publisher constructor identifier | identifier |
| `constructorRef` | Publisher constructor slug | text |
| `name` | Published entity or event name | text |
| `nationality` | Publisher nationality label | text |
| `url` | Publisher reference URL; not evidence of version availability | URL |

### `drivers.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `driverId` | Stable publisher driver identifier | identifier |
| `driverRef` | Publisher driver slug | text |
| `number` | Car/permanent number as recorded in this table; not a stable join key | integer/text |
| `code` | Abbreviated driver code | text |
| `forename` | Given name; display lookup, not predictor | text |
| `surname` | Family name; display lookup, not predictor | text |
| `dob` | Date of birth; not predictor | YYYY-MM-DD |
| `nationality` | Publisher nationality label | text |
| `url` | Publisher reference URL; not evidence of version availability | URL |

### `pit_stops.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `raceId` | Publisher Grand Prix identifier | identifier |
| `driverId` | Stable publisher driver identifier | identifier |
| `stop` | Sequential stop number for a driver in that GP | count |
| `lap` | Lap of the stop | lap number |
| `time` | Pit-stop clock time, not an independently certified availability timestamp | HH:MM:SS |
| `duration` | Published pit-stop duration string | seconds/formatted duration |
| `milliseconds` | Elapsed duration in milliseconds; interpretation depends on table | milliseconds |

### `qualifying.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `qualifyId` | Publisher qualifying-record key | identifier |
| `raceId` | Publisher Grand Prix identifier | identifier |
| `driverId` | Stable publisher driver identifier | identifier |
| `constructorId` | Stable publisher constructor identifier | identifier |
| `number` | Car/permanent number as recorded in this table; not a stable join key | integer/text |
| `position` | Published rank; original source/status semantics must be checked | ordinal rank |
| `q1` | Best Q1 lap-time string | minutes:seconds.milliseconds |
| `q2` | Best Q2 lap-time string | minutes:seconds.milliseconds |
| `q3` | Best Q3 lap-time string | minutes:seconds.milliseconds |

### `races.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `raceId` | Publisher Grand Prix identifier | identifier |
| `year` | Championship season | year |
| `round` | GP round within season | ordinal round |
| `circuitId` | Circuit identifier; joins races to circuits | identifier |
| `name` | Published entity or event name | text |
| `date` | Published race date; source calendar conventions require circuit-local reconciliation | YYYY-MM-DD |
| `time` | Published race start clock, generally UTC; reconcile documented calendar exceptions | HH:MM:SS/blank |
| `url` | Publisher reference URL; not evidence of version availability | URL |
| `fp1_date` | Scheduled fp1 date as published | YYYY-MM-DD/blank |
| `fp1_time` | Scheduled fp1 clock as published | HH:MM:SS/blank |
| `fp2_date` | Scheduled fp2 date as published | YYYY-MM-DD/blank |
| `fp2_time` | Scheduled fp2 clock as published | HH:MM:SS/blank |
| `fp3_date` | Scheduled fp3 date as published | YYYY-MM-DD/blank |
| `fp3_time` | Scheduled fp3 clock as published | HH:MM:SS/blank |
| `quali_date` | Scheduled quali date as published | YYYY-MM-DD/blank |
| `quali_time` | Scheduled quali clock as published | HH:MM:SS/blank |
| `sprint_date` | Scheduled sprint date as published | YYYY-MM-DD/blank |
| `sprint_time` | Scheduled sprint clock as published | HH:MM:SS/blank |

### `results.csv`

| Field | Meaning | Unit / format |
|---|---|---|
| `resultId` | Publisher result-record key | identifier |
| `raceId` | Publisher Grand Prix identifier | identifier |
| `driverId` | Stable publisher driver identifier | identifier |
| `constructorId` | Stable publisher constructor identifier | identifier |
| `number` | Car/permanent number as recorded in this table; not a stable join key | integer/text |
| `grid` | Starting-grid rank; not a current-GP predictor | ordinal rank |
| `position` | Published rank; original source/status semantics must be checked | ordinal rank |
| `positionText` | Publisher display classification/status | text |
| `positionOrder` | Publisher sorting position including unclassified entries; not an official classified rank substitute | ordinal order |
| `points` | Championship points in this result | points |
| `laps` | Completed laps | count |
| `time` | Published result elapsed time or gap string | formatted duration/text |
| `milliseconds` | Elapsed duration in milliseconds; interpretation depends on table | milliseconds |
| `fastestLap` | Lap number of fastest lap | lap number |
| `rank` | Fastest-lap ranking | ordinal rank |
| `fastestLapTime` | Fastest-lap duration string | minutes:seconds.milliseconds |
| `fastestLapSpeed` | Average speed on fastest lap | kilometres/hour |
| `statusId` | Publisher status identifier; status lookup table not supplied in these seven inputs | identifier |

## Derived prediction tables

- `derived/2019_2025_verified_inputs_v3.csv`:2,938 input-only driver/GP rows, key `(raceId, driverId)`.
- `derived/2019_2025_verified_core_v3.csv`:same keys/inputs plus audited targets; labels are separate from inference.
- `derived/2019_2025_momentum_features_v1.csv`:same input keys plus lagged features and contributing-version provenance.

The dictionary below covers the union of actual delivered CSV headers. Shared raw identity fields retain the definitions above. Provenance, status flags and target fields are not automatically eligible learned features.

| Field | Meaning | Unit / format |
|---|---|---|
| `raceId` | Publisher Grand Prix identifier | identifier |
| `year` | Championship season | year |
| `split` | Original chronological partition: train, validation or test | category |
| `driverId` | Stable publisher driver identifier | identifier |
| `constructorId` | Stable publisher constructor identifier | identifier |
| `circuitId` | Circuit identifier; joins races to circuits | identifier |
| `qualifying_position` | Source-verified qualifying rank, blank for unranked status; not final starting grid | ordinal rank |
| `qualifying_position_missing` | One when qualifying rank is missing, otherwise zero | binary |
| `qualifying_status` | Recorded rank/status interpretation from qualifying audit | category |
| `qualifying_day_local` | Actual qualifying date in circuit local time | YYYY-MM-DD |
| `cutoff_local` | Approved prediction cutoff with timezone offset | ISO 8601 timestamp |
| `classification_file` | Retained native qualifying evidence path; body omitted from delivery | source path |
| `classification_source_url` | Original qualifying evidence URL | URL |
| `classification_sha256` | Original qualifying evidence fingerprint | SHA-256 |
| `population_update_source_url` | Evidence for pre-cutoff roster exception when applicable | URL/blank |
| `input_audit_passed` | Original input-audit flag, one for admitted rows | binary provenance flag |
| `final_model_eligible` | Eligibility flag recorded in the frozen input selection; not a model score | binary flag |
| `driver_recent_mean_classified_finish` | Mean numeric classified rank in last five recorded driver entries | mean rank/blank |
| `driver_recent_podium_rate` | Podium share in those driver entries | share 0–1/blank |
| `driver_recent_unclassified_rate` | Share without numeric classified rank in those entries | share 0–1/blank |
| `driver_history_count` | Recorded prior driver entries used, at most five | count |
| `driver_classified_history_count` | Those entries with numeric classified rank | count |
| `team_recent_mean_classified_finish` | Mean of per-GP mean classified ranks over last five current-season team GP with numeric ranks | mean rank/blank |
| `team_recent_podium_rate` | Mean per-GP team entrant podium share over recent GP | share 0–1/blank |
| `team_recent_unclassified_rate` | Mean per-GP team entrant unclassified share over recent GP | share 0–1/blank |
| `team_history_gp_count` | Recent current-season team GP used, at most five | count |
| `team_recent_classified_gp_count` | Recent team GP with at least one classified entrant | count |
| `team_recent_entry_count` | Team entrant observations across recent GP | count |
| `team_season_podium_rate` | Mean per-GP team entrant podium share across prior team GP this season | share 0–1/blank |
| `team_season_gp_count` | Prior current-season GP containing the team | count |
| `history_raceIds` | Contributing historical GP, calendar-ordered and pipe-delimited | identifier list |
| `history_version_ids` | Corresponding historical version identifiers | version list |
| `history_latest_publication` | Latest contributing version availability timestamp | ISO 8601 timestamp/blank |
| `momentum_verified` | Original feature verification flag | binary provenance flag |
| `feature_version` | Frozen feature-build version identifier | text |
| `podium` | Outcome label, one for actual podium member; never a same-GP predictor | binary target |
| `target_verified` | Original target-audit flag | binary provenance flag |
| `target_source_url` | Official target evidence URL | URL |
| `target_source_file` | Original target evidence path; body omitted | source path |
| `target_source_sha256` | Original target evidence fingerprint | SHA-256 |

## Historical JSON versions

`derived/2019_2025_historical_versions_v1.json` contains top-level `history_version`, `policy_file` and `versions`. Each version records `raceId`, `year`, `round`, `version_id`, `published_at`, `publication_utc_earliest`, `first_applicable_prediction`, `certified`, `source_sha256`, `rows` and `payload`. Availability timestamps are timezone-aware; `rows` is a population count. `certified` retains the original audit's flag and does not mean this runtime rechecked omitted native documents. The payload records the race, availability instant and entrant rows with stable driver/constructor IDs, numeric `position` or blank, `result_status`, source path and source hash. Allowed statuses are classified, not_classified, disqualified and did_not_start; only classified rows have a numeric rank. The source hash distinguishes a structured payload fingerprint from the native source fingerprints on individual rows.

Four historical routes retain corroborated provisional values and Britain 2021 uses a dated-report availability route. The engine requires a version available by cutoff for every preceding calendar GP, including events excluded as prediction examples. Driver history can cross seasons within this window; team history resets annually. See [the historical source policy](../data/historical_source_policy_v1.json), [model guide](docs/model_and_momentum.md) and [verification scope](docs/delivery_verification_scope.md).

## Other delivered data

`delivery/race_decisions.csv` records the 152-GP admission/exclusion and history references. `delivery/original_artifact_catalogue.csv` records1,498 original paths, hashes, sizes, available URLs and inclusion/omission reasons. Original manifests under `freezes/` retain their exact bytes as lineage. Some refer to omitted bodies and are not portable full-audit entry points; use script 90 for numerical verification.

`experimental/jolpica/` contains immutable seed API snapshots with source/time/hash metadata and a separate data notice. `experimental/runtime_cache/` is the writable working store, generated after extraction and excluded from the ZIP. Experimental values do not become core-certified data; structural/round checks do not independently establish a complete entrant roster. [Source notice](EXPERIMENTAL_DATA_NOTICE.md).
