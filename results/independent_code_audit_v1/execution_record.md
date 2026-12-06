# Audit execution record

## Prompt

The following is the audit request with transport line continuations removed. The supplied workspace instructions were also read in full from `AGENTS.md` before analysis.

> Perform an independent, read-only audit of Sara’s F1 podium-prediction project. Work in English and make your own assessment rather than accepting existing reports as proof.
>
> Read AGENTS.md first. Distinguish the original full-audit environment from the document-free submission candidate at:
> dist/sara_f1_submission_candidate/
>
> Audit both the scientific workflow and the delivered implementation. Focus on:
> - temporal leakage and availability of predictors at the declared cutoff;
> - train/validation/test separation, preprocessing and model selection;
> - driver/team identities, missing ranks, historical coverage and season resets;
> - agreement between saved predictions, metrics and their interpretation;
> - whether the delivery profile preserves numerical results and clearly discloses that native documents are not bundled or rechecked;
> - reproducibility, missing dependencies and misleading documentation.
>
> Independently recompute the headline membership metrics from saved prediction rows before consulting the existing summaries. Do not import the project’s metric helpers for this calculation. Record any expected results you encountered beforehand; do not claim a blind audit.
>
> Trace representative code paths and inspect source evidence where available. Passing tests and matching hashes are supporting evidence, not proof that the underlying assumptions are correct.
>
> The final test is consumed. Do not train, tune, change features, admit/exclude races, regenerate scientific predictions, modify frozen artifacts, download external sources or write the reflection. Do not fix findings silently. Run checks only when you have established they will not overwrite existing outputs; use a scratch copy if necessary.
>
> Write only new audit outputs under results/independent_code_audit_v1/.
> Produce:
> 1. A concise audit report.
> 2. A machine-readable findings list.
> 3. Your independent metric calculations and reproducible calculation code.
> 4. A record of the prompt, inspected files, executed checks and limitations.
>
> For every finding, state severity, exact file/line, evidence, consequence, uncertainty and recommended action. Separate confirmed defects, potential risks, documentation issues and false alarms. Do not invent findings.
>
> Record execution dates and exposed model/version metadata only when actually available. State explicitly which checks you did not perform.
>
> Finish by explaining whether any confirmed issue materially undermines the reported results or the submission candidate. Do not claim that absence of findings proves correctness.

## Order and prior exposure

1. Read `AGENTS.md` first, then opened `plan.md` and `data/README.md`. A combined terminal read of the latter two was truncated, so only visible portions of that read informed the audit.
2. Before calculating metrics, the instructions and visible plan disclosed the 48 test GP, 958 rows, 2024–2025 test window, 99 development GP, 2019–2023 fitting window, retained logistic C=1, and a small final-test advantage. They described prior replay agreement and gave exact **common-ten-GP autonomous comparison** hits (18/16 with both references at 19), plus earlier manual-check expectations. Those are different from the full-test totals. Inspected sample rows also exposed their scores and labels. The audit was not blind. I did not see the full-test membership numerators before calculating them.
3. Calculated and saved original and candidate metrics from `predictions.csv` and `reference_predictions.csv` using standard-library code. Only afterward opened the existing final-test report and summary, then other modelling, evidence and delivery documents. Compared summaries and traced code/source decisions.
4. Checked fitting metadata, hashes and source evidence. Ran numerical verification and a mocked cache refresh on a temporary extracted ZIP after reviewing the write paths. The temporary extraction was created and cleaned under this audit directory. No project outputs outside it were written.

## Execution

Commands below are relative to the project root and use `-B` to avoid bytecode cache writes. Calculators emit JSON to standard output. The corresponding saved output names are listed after each command.

| Check | Command | Output |
|---|---|---|
| Independent original metrics | `python3 -B results/independent_code_audit_v1/recompute_metrics.py .` | `metrics_original.json` |
| Independent candidate metrics | `python3 -B results/independent_code_audit_v1/recompute_metrics.py dist/sara_f1_submission_candidate` | `metrics_candidate.json` |
| Frozen data, split, feature arithmetic, labels, reported counts and ZIP | `python3 -B results/independent_code_audit_v1/check_structure.py` | `structure_checks.json` |
| Reapply both selection rules on saved development outputs | `python3 -B results/independent_code_audit_v1/check_selection.py` | `selection_checks.json` |
| Local FIA/F1 source samples | `.venv/bin/python -B results/independent_code_audit_v1/check_source_samples.py` | `source_checks.json` |
| Fitted-state inspection, extracted numerical verifier and cache-refresh reproduction | `dist/sara_f1_submission_candidate/.venv/bin/python -B results/independent_code_audit_v1/check_runtime.py` | `runtime_checks.json` |
| Existing candidate dependency consistency | From the candidate directory, `.venv/bin/python -B -I -m pip --isolated check` | No broken requirements. Pip reported that its normal cache path was unavailable and disabled it. |

The numerical verifier is the only original publishing command run and writes only to the extracted scratch directory. The cache regression uses a patched network reader and never connects to the API. It loads the agent and invokes its integrity guard without invoking its prediction method. The probe’s synthetic clock is fixture data. Static inspection used local `rg`, `nl`, CSV/JSON parsing, and read-only PDF text extraction. No project metric helper supplied the independent test or selection calculations. The project’s verifier metrics are included only as a separate corroborating output.

## Inspected materials

- **Policies and context:** `AGENTS.md`, visible portions of `plan.md` and `data/README.md`, root `README.md`, `data/cutoff_policy_2026_12_01.json`, `data/historical_source_policy_v1.json`, `data/model_spec_momentum_v2.json`.
- **Source and admission code:** `src/33_audit_2025_season.py`, `src/40_verify_2024_cutoff_exceptions.py`, `src/46_close_2019_2025_selection.py`, `src/64_reconcile_historical_value_availability.py`, `src/65_freeze_verified_history.py`, `src/66_build_verified_momentum.py`, `src/verified_momentum.py`, `src/momentum.py`. Read the selection decisions, publication ledgers and historical version ledger. The source check code identifies every sampled PDF/capture. Sampled event and history paths include Bahrain, Singapore, Mexico and São Paulo 2024, Spain and São Paulo 2025, and Britain 2021. Where applicable the inspection used native qualifying/entry/race documents, FIA indices and nodes, pre-start witness documents and dated local F1 captures.
- **Model and results:** `src/54_train_qualifying_baseline.py`, `src/67_compare_momentum_models.py`, `src/69_bounded_model_search.py`, `src/70_evaluate_final_test.py`, `src/model_search_v2.py`, `src/podium_model.py`, `src/momentum_model.py`; frozen input, feature, and labelled core CSVs; historical payloads and entrant/constructor identity tables; final model and reference Joblib files; saved development and test prediction rows, final per-race and summary files, final report and bounded search summary. Original hashes were checked against selection, history, feature, v1 selection, v2 final model and v2 final test manifests.
- **Runtime and disclosure:** original `src/podium_agent.py`, `src/prediction_agent.py` and delivered copies/entry points relevant to replay and audit, including `src/delivery_integrity.py`, `src/delivery_agent.py`, `src/88_serve_delivery_agent.py`, `src/90_verify_delivery.py`, `src/78_serve_separate_sections.py`, `src/experimental_feed.py` and `src/experimental_forecast.py`. Inspected the delivered manifest, ZIP inventory, requirements, delivery README, scope and release notes, research-code README, audit/replay JS and HTML, representative tests and the manual-check documentation. Historical test pass counts in project reports were not independently rerun.

## Observed metadata

- Execution on **2 December 2026**, Europe/Rome time (CET, UTC+01:00).
- Python 3.14.2 on macOS ARM64. Observed scikit-learn 1.9.1, pandas 3.1.1, NumPy 2.5.5, joblib 1.6.0 and pypdf 7.2.0. The search summary also records scikit-learn 1.9.1.
- Fitted project model `final_model_v2`, configuration `logistic_C1`. Both fitted estimators expose `LogisticRegression`, C=1.0, seed 42. Frozen evaluation `final_test_v2`. Delivery verification profile `submission_numeric_v4`.
- The audit interface did not expose a concrete audit-assistant model identifier or build. No such identifier is inferred. The delivered historical workflow uses saved statistical models and no runtime LLM.

## Limitations and checks not performed

- No fit, refit, tuning, regenerated predictions, changes to frozen features, race admissions/exclusions, cutoff or scientific artifacts. No reflection was written. Rebuilding the numerical features and calculating metrics from saved rows are audit calculations.
- No external browsing or source downloads, live-source freshness checks, live forecast, browser or HTTP exercise during this audit. Tested one mocked cache refresh. No fresh package install, cross-platform run, full existing test-suite rerun or model inference.
- No exhaustive native-source re-audit, archive completeness certification, publisher authenticity or redistribution-rights assessment. Hash agreement tests integrity of the retained versions. Publication bounds were checked against recorded times and local evidence was sampled. The original dates of first availability cannot be proven from every retained capture.
- No independent opening or refresh of Sara’s workbooks and no independent reconstruction of the autonomous project. The shipping verifier incidentally checks stored autonomous comparison counts. It does not substitute for inspecting that separate run.
- No generalisation or calibration inference, modelling alternatives, sensitivity analysis, or confirmation of undocumented historical runs. The test stays consumed.
