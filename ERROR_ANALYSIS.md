# Error analysis

**Sara Marchi**

## Scope and current state

This document separates mistakes in the coding/analysis workflow, source-data limitations and errors made by the fixed podium predictor. The detailed chronological record is preserved in [the development appendix](support/docs/development_error_log.md).

The scientific model is frozen, the 2024–2025 test is consumed, and Sara's supplied Excel membership checks have been technically reviewed. This analysis does not change model parameters, features, source admission or race exclusions. The separate autonomous project has now been reviewed in [the workflow comparison](support/docs/guided_autonomous_comparison.md); that retrospective comparison is documented separately from the completed independent audit and clean-execution checks in the [verification guide](support/docs/verification.md).

## How errors were detected

Different checks answer different questions. Official-document comparisons test source content and availability; key/count guards expose joins and parsing failures; regression tests exercise specific failure mechanisms; hashes protect frozen bytes. Sara's Excel formulas and pivots independently recalculate membership metrics, while Codex's later inspection verifies those supplied formulas and aggregates. A successful hash check cannot establish that an original sporting assumption was correct, and a passing synthetic test cannot certify real source availability.

Prediction errors below are recalculated from existing frozen tables with [script 80](support/research_code/80_describe_fixed_test_errors.py), without loading or fitting a model. It checks unique and matching race/driver keys, identical targets, three picks and three actual podium members per GP, every row's error label, and agreement with all 48 original per-GP counts. Aggregate membership, Brier and clipped log-loss metrics agree with the original summary. Input hashes are checked before and after generation. [The receipt](results/final_error_analysis_v1/receipt.json) records inputs, generator and output hashes.

## Consequential analysis-agent mistakes and corrections

The entries below are selected for their analytical consequences. They are actual recorded issues, not hypothetical failures or an exhaustive count of all implementation mistakes. Full details and additional cases retain their original E-identifiers in the appendix.

| Recorded issue and location | Detection and potential consequence | Correction and verification | Remaining limit |
|---|---|---|---|
| **E001: missing-value parsing**, `src/01_audit_data.py` | Inspecting literal CSV values showed that the first implementation missed doubled-backslash N sentinels. An intermediate fix also treated valid literal N as missing. This could distort missing counts and preprocessing. | Require at least one leading backslash for the N sentinel; compare parsed counts with separate literal-frequency counts. Original raw hashes are retained. | Recognising a sentinel does not establish why a value is absent. |
| **E007: matching drivers by car number**, `src/07_compare_fia_qualifying.py` | An official event number of 1 failed to match a raw permanent number of 33, creating spurious population discrepancies. | Match identity using names/roster/stable driverId and retain number differences separately. `tests/test_fia_extraction.py` includes the 33-to-1 case. | Name and roster reconciliation still requires source-specific review. Car number is not a predictor. |
| **E009: reserve-driver contamination**, `src/19_import_web_entry_readings.py` | Whitespace parsing crossed a blank-line boundary and included P1-only reserves. A roster-count guard stopped the candidate run before signoff. | Restrict horizontal whitespace and stop at the reserve section. `tests/test_web_entry_readings.py` exercises the real Spanish 2021 boundary. | A count alone is insufficient; roster identities must also match. |
| **E003 and E011: timing exceptions and premature audit closure**, source-cutoff and selection workflow | Actual schedule evidence exposed same-day qualifying/race, and unfinished source extractions initially looked like sporting disagreements. Describing an unfinished conservative selection as closed overstated progress. | Sara approved a first-final-before-start exception, later extended explicitly for first finals after midnight. Missing extraction is labelled missing evidence; the later v3 selection records 147 admissions and five source-based exclusions. Old versions remain intact. | Five examples remain excluded because required evidence was not established. This does not prove their sporting data incorrect. No admission uses model errors. |
| **E010 and E015: inefficient source collection**, transfer configuration and season recovery | A queued batch continued after the first HTTP429; repeated season-specific recovery also consumed avoidable time. Sara challenged the pace. | Stop/refrain from retrying failed batches, retain successful captures, and use one resumable URL-based inventory with common gates and an exception ledger (scripts42–45). | External availability is outside the agent's control. Neither cached success nor absence from an index proves archive completeness. |
| **E020: an unnecessary workflow dependency**, `src/54_train_qualifying_baseline.py` | Waiting for all historical certification delayed a qualifying-only baseline that did not need historical features. The initial chronology parser also rejected valid mixed-precision ISO timestamps before fitting. | Separate the baseline from enhanced-model history certification; parse explicit timezone-aware ISO values individually. `tests/test_qualifying_baseline.py` covers mixed precision and reversed chronology. | Momentum still required real historical verification; synthetic checks were not presented as a substitute. |
| **E023: equating value availability with a particular final PDF**, scripts63–65 | The historical audit initially demanded locating and dating a particular final PDF even where all selected values were already officially public. This created unnecessary source gaps. | Verify actual earlier values and independently corroborate them with official finals. Four earlier FIA tables remain explicitly provisional; Britain 2021 uses a full dated report. No later-final value fills an earlier gap. The source policy and history freeze preserve this distinction. | This is an agent methodological refinement, not an approval attributed to Sara. It does not relax qualifying cutoff rules or prove a missing final-PDF publication minute. |
| **E024: moving toward test too early**, development planning | Sara asked whether bounded model improvement should precede opening the test. The first proposed next step had skipped that opportunity; the test was still unopened. | Prewrite seven candidates, original-training chronological folds, one validation challenger and a stopping rule. The challenger failed the gate and the existing configuration was retained (script 69, `data/model_spec_momentum_v2.json`). | Validation selection can be optimistic. A negative search result is not a performance improvement, and the consumed test cannot now justify another search. |

Traceable supporting artifacts include [the closed selection report](results/2019_2025_selection_v3_report.md), [historical-value report](results/historical_values_v1_report.md), [historical source policy](data/historical_source_policy_v1.json), [bounded-search report](results/model_search_v2/report.md) and [the retained regression suite](tests). These are evidence references, not a claim that every archived extraction was rerun for this document.

## Source and presentation problems are distinct from forecasting errors

The raw snapshot and official documents sometimes differ in qualifying rank, classification state or version. For example, Sara identified the Britain 2023 fuel-sample disqualification note; Codex compared the corresponding raw ranks and applied source-backed derived corrections. Explicit DQ/NC/DNS states retain missing ranks. Scanned tables, superscript footnotes and repeated fastest-lap names required source-bound extraction checks. A page labelled “Final Race Classification” for Bahrain2021 actually enclosed qualifying columns; native content, not the index label, determined the session. These cases are documented in the appendix and historical reports; raw CSVs were not rewritten.

Sara's spreadsheet exports accidentally replaced two frozen prediction CSVs with summary sheets. The exports were preserved and the original CSV bytes restored only after candidate hashes matched the original manifest. No test rerun was used to recreate predictions. Her Excel workbook also displayed some accented names incorrectly because of import encoding; numeric identities, picks and targets matched, and probability differences were below 1e-14. All per-GP and summary membership checks passed. The original supplied workbooks were not edited or refreshed in Excel. See [Sara's check record](support/docs/manual_checks_sara.md) and [restoration receipt](data/manual_checks/sara_2026_12_02/restoration_receipt.json).

The first interface and some guides were written in Italian before Sara specified an entirely English submission. A separate English release preserves the frozen original and checks unchanged predictions. The submission uses the separate English interface and current English guides; original evidence and numerical results retain their original bytes. This was a requirement-elicitation/presentation issue; translation did not improve the predictor.

## Fixed-model prediction errors

The test contains 48 GP and 958 driver observations from 2024–2025. Both models were fitted on the same 99 development GP from 2019–2023. A correct membership is a selected driver on the actual podium; it does not require the correct first/second/third ordering. For race r, hits are the size of the intersection between its three selected and three actual members. Mean hits divides their sum by 48; complete share counts GP with three hits and divides by 48.

| Measure | Momentum model | Qualifying-only reference |
|---|---:|---:|
| Correct memberships out of 144 | 101 | 99 |
| Mean correct members per GP | 2.1042 | 2.0625 |
| Complete three-member podiums | 15/48 (31.25%) | 12/48 (25.00%) |
| Brier score | 0.06598104 | 0.06679893 |
| Log loss | 0.22007585 | 0.23387686 |

The momentum model has **43 missed podium members and 43 false-positive selections**. Equal counts follow from selecting exactly three against three actual members; these are paired consequences of selection, not 86 independent race failures. Its distribution is zero hits in one GP, one in eight, two in 24 and three in 15. The corresponding reference counts are one, seven, 28 and 12 GP. High accuracy across mostly non-podium driver rows would obscure the actual forecasting task.

Seven GP improve over the reference, five worsen and 36 have equal hit counts. In 2024 the membership totals are 47 versus 45; in 2025 both are 54. Equal membership totals do not imply equal selections, complete-podium counts or probability quality. The gain is modest and concentrated rather than a uniform improvement.

### Traceable examples

The examples are descriptive and selected after examining the fixed test. They do not form prespecified subgroup tests. The generated report lists **all** improved and worsened GP, including unfavourable cases; [the per-GP table](results/final_error_analysis_v1/per_race.csv) contains all 48 races.

- **Japan 2024, raceId1124:** momentum identifies all three actual members, Verstappen, Pérez and Sainz, while the reference identifies two. This demonstrates one beneficial selection change, not a verified causal contribution from team form.
- **Monaco 2024, raceId1128:** momentum identifies two members while the reference identifies all three. Momentum selects Verstappen and misses Piastri. Adding history can also displace a correct qualifying-based choice.
- **São Paulo 2024, raceId1141:** both methods identify zero members. Momentum selects Leclerc, Norris and Russell; the actual membership is Verstappen, Ocon and Gasly. This establishes a shared failure on one race, without attributing it to weather or strategy.
- **Britain 2025, raceId1156:** Hülkenberg is missed with momentum probability approximately 0.0013. This illustrates a low-probability positive outcome. It does not establish a general calibration defect from one case.

All 43 misses and 43 false positives, with driver IDs, probabilities and reference decisions, are in [the membership-error table](results/final_error_analysis_v1/membership_errors.csv). Probability examples in [the generated report](results/final_error_analysis_v1/report.md) use explicit selection rules: the three highest-probability false positives and three lowest-probability missed members.

Brier and log loss assess probabilities for every entrant; membership hits assess the top-three ranking. A selected driver's probability need not exceed 0.5, and independent probabilities need not sum to three. Brier/log loss are losses, not accuracy percentages, and lower values alone do not demonstrate calibration. Script80 uses float64 epsilon clipping for log loss to match the original evaluation.

## Limits and implications for reliance

Only two final-test seasons are observed, with GP sharing drivers, teams and changing competitive conditions. No confidence interval, significance test or formal calibration study is claimed. The two additional correct memberships do not establish general superiority or demonstrated future accuracy. Test/validation changes also reflect the larger predeclared development refit, not solely a shift in seasons.

The data contain no verified pre-race weather or direct team-strategy/engine-change measurements. A subsequent [São Paulo2024 case study](support/docs/sao_paulo_2024_case_study.md) examines official race accounts for that shared failure and separates qualifying context from unpredictable later developments. Causes were not investigated across all named errors, and this one post-hoc case does not establish that adding a variable would recover its podium. Recent performance is a predictive association. Missing ranks, driver cold starts, team season resets, five excluded examples and the documented historical-source caveats limit the conclusions. Exclusions were evidence-driven, not selected to hide poor forecasts.

For source reconciliation, agent output requires native-document and timing checks; plausible text, an official logo or agreement with current results is insufficient. For modelling, enforce time boundaries and a written stopping rule before seeing test results. For presentation, distinguish source evidence, automated checks and Sara's actual work. Sara's interventions on scope, efficiency and the bounded improvement step are documented as part of the guided workflow; the separate autonomous comparison has its own retained inputs and results.

The experimental future-race route uses separately labelled public API inputs and does not inherit the full FIA audit. Tests caught an overly early acquisition-time gate and exercise missing-qualifying/history blocks; those software checks are not live accuracy evidence. A separate [Abu Dhabi 2026 experimental forecast](support/prospective_trial/README.md) was issued on 6 December at 09:37 Italy, before the scheduled race start, using FIA final qualifying captured before the Saturday information cutoff and experimental current-season API history. Qualifying API availability delayed the original route; the alternative roster parser initially omitted NZL, and its guard blocked inference until the input was corrected. The model, historical test and issued forecast remain unchanged. The saved forecast and its offline calculation check are available in the experimental interface. No race-outcome evaluation or prospective accuracy claim is made here. Historical replay consistency is also different from a new independent prediction test.

The final test remains consumed. Findings here cannot justify changing parameters, feature definitions or admissions and reusing that test as untouched. A substantive scientific repair requires a disclosed new version and an appropriate future evaluation, not a silent correction of the score.

## Reproduction and subsequent verification

The [clean-environment check](support/docs/clean_execution.md) found a packaging error: following frozen manifests alone omitted transitive dynamic-import helpers needed by README command46. The initial copy failed before verification with a missing script 33. An explicit local-code dependency expansion added 11 unchanged source files, and the failed command then passed. The isolated runtime's 32 targeted tests, all 48 historical replays and real server entry point also pass. This was an incomplete copy recipe, not a source/model defect; initial failure and correction receipts remain available. No complete source recollection, model retraining or new prospective accuracy result is claimed.

The delivered numerical check is `.venv/bin/python src/90_verify_delivery.py`. The original error-description generator is retained under `support/research_code/` for inspection; it requires original development dependencies and is not the portable runtime entry point. The [generated summary](results/final_error_analysis_v1/summary.json) and receipt preserve the descriptive calculation without changing predictions.

The original evaluation report's creation-time human-check flag remains unchanged. [Sara's later check](support/docs/manual_checks_sara.md) records the completed spreadsheet work. The [autonomous comparison](support/docs/guided_autonomous_comparison.md), [independent audit](results/independent_code_audit_v1/report.md), [cache correction](support/docs/cache_fix_v5.md) and [verification guide](support/docs/verification.md) document subsequent checks and their limits.

### Independent audit finding D01: mutable cache pinned as immutable

The separate audit reproduced an operational failure in the earlier v4 delivery: a successful refresh rewrote the experimental index and blocked historical replay, audit access and a fresh startup. The saved scientific files were unaffected. V5 corrected the defect by retaining a protected seed and using a separate writable runtime store. Mocked HTTP refresh, subsequent replay/audit access, fresh-interpreter replay, snapshot corruption rejection and all 958 frozen probability comparisons pass in the 39-test suite. Original audit findings are preserved rather than rewritten. The documentary v6 edition retains that same runtime implementation.

The audit also identified a weaker dated-report publication bound for Britain 2021 and a structural, rather than independently reconciled, experimental entrant-roster gate. These remain disclosed limitations; the cache fix does not resolve them or change source admission. No exhaustive new native-source audit or prospective accuracy claim is made.

### Final packaging check: authored reflection PDF

A full-suite check from an extracted v12 ZIP found that the earlier no-PDF packaging assertion also rejected Sara Marchi’s newly added reflection. V13 explicitly permits only `REFLECTION.pdf`, checks its PDF signature and continues to reject all native-source PDFs. This was an outdated packaging-test assumption, not a prediction or data error. The final distribution check records the rerun; scientific files and the original prospective forecast remain unchanged.
