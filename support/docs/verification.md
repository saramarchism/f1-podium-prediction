# Verification map

Verification combines source checks, Sara's calculations, independent analysis review and software regression. Each answers a different question; none proves universal correctness.

| Evidence | What it establishes | Limits / record |
|---|---|---|
| Qualifying/source decisions | Recorded pre-cutoff inputs, source-backed corrections and 152 admission/exclusion decisions | Native documents are not distributed or newly audited by replay; [scope](delivery_verification_scope.md), [decision ledger](../../data/delivery/race_decisions.csv) |
| Historical audit | Recorded151 prior-GP versions /3,018 observations and time-safe lag construction | Four provisional-value routes and Britain 2021 dated-report evidence remain explicit; [history report](../../results/historical_values_v1_report.md) |
| Sara's source and Excel checks | Her official-document examples and membership-metric recomputation, separately technically reviewed | No human probability-score check or native Excel refresh claimed; [record](manual_checks_sara.md) |
| Autonomous analysis | A real separate run from the same original raw inputs and a numerical review of common races | Retrospective and unequal methods/coverage, not a controlled guidance experiment; [comparison](guided_autonomous_comparison.md) |
| Fresh-session audit | Independent stored-metric recomputation and sampled source/code review, exposing cache finding D01 | Not blind, no exhaustive source re-audit or retraining; [original report](../../results/independent_code_audit_v1/report.md) |
| Clean installation | Original and first document-free runtime executed with newly installed pinned dependencies | macOS ARM64, Python 3.14.2; later v5/v6 checks reused the isolated environment; [execution](clean_execution.md) |
| Cache regression and replay |39 tests, successful mocked refresh, replay/audit HTTP access, fresh-interpreter replay, corruption rejection and 958 saved probability/pick matches | Synthetic responses, no live prospective accuracy; [v5 checks](../../results/delivery_release_v5/candidate_checks.json), [test log](../../results/delivery_release_v5/candidate_tests.txt) |
| Numerical verifier | Rebuilds44,070 feature values, recalculates 101/99 membership totals and recorded proper scores | No fitting/inference in the numerical checker and no source-content re-audit; [receipt](../../results/delivery_release_v5/candidate_numerical_check.json) |

## Independent findings and dispositions

D01 was a confirmed high-severity operational defect in v4: refreshing the optional cache changed a pinned file and blocked replay/startup. V5 separates immutable seed snapshots from the writable cache; body hashes and cutoff gates remain enforced. The [fix record](cache_fix_v5.md) and regression evidence document the correction. The v6 documentation edition retains that same runtime.

R01 identifies weaker posting-time evidence for the Britain 2021 dated report. R02 identifies a potential experimental incomplete-entrant-roster risk despite structural/round coverage checks. These remain limitations, not fixes credited to the cache change. W01's progress wording now describes numerical artifacts; current README/setup and receipt-write documentation address the presentation issues W02/W03. [Original findings](../../results/independent_code_audit_v1/findings.json) remain unchanged.

## Reading original records

Original reports, manifests, autonomous snapshot and audit outputs retain their creation-time wording and fields. For example, the frozen evaluation's human-check flag predates Sara's later completed spreadsheet check. Earlier documentation is collected under [the historical archive](archive/README.md); its old statuses and paths are not current instructions. Current guides describe subsequent work without silently rewriting the evidence.

All recorded scientific outputs are unchanged by cache and documentation revisions. Historical replay reproduces a consumed evaluation, not a new held-out test. The package contains no proof of real future performance, formal calibration, causal weather/strategy effects or statistically established superiority.

## Final distribution check

The current suite contains 44 tests: the 39 earlier runtime checks plus five saved-trial checks. Final checks use an extracted ZIP and the existing isolated Python 3.14.2 environment, not a new dependency installation. The v12 full-suite run caught a packaging assertion that rejected every PDF, including the newly added authored reflection. V13 narrows the allowed PDF set to exactly `REFLECTION.pdf`; native FIA documents remain excluded. This correction changes neither the prediction runtime nor the scientific artifacts. [Final check record](../../results/final_delivery_check_v13/report.json) records the current result.
