# F1 podium prediction after qualifying

**Sara Marchi**

Sara Marchi's individual AI project uses qualifying position, recent driver form and current-season team momentum to predict **Grand Prix podium membership**, rather than exact finishing order. Codex assisted with analysis and implementation; Sara guided methodological decisions and performed the source and spreadsheet checks documented below. The delivered agent is a deterministic Python workflow using saved statistical models, with no runtime LLM or API key.

## FIA-assisted Abu Dhabi trial

Open `/experimental` and select **Open saved FIA forecast** in the top panel. This displays the original forecast issued on 6 December at 09:37 Italy, with Saturday's information cutoff. **Verify saved calculation** reconstructs all 330 feature values and 22 model probabilities/picks from the captured numerical/API inputs, without network access, fitting or issuing a new forecast. Original probabilities, selections and timestamps remain unchanged.

The collapsible **live API workflow** is separate and still requires API qualifying. FIA documents are not automatically imported through that workflow. See [the trial report](support/prospective_trial/README.md). This single experiment does not validate 2026 accuracy or change the historical test.

## Four submission components

| Component | Location |
|---|---|
| README | This page: question, method, results and execution instructions |
| Code | [src/](src/), with runtime assets, data and saved models in the folders below |
| Error analysis | [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md) |
| One-page personal reflection | [REFLECTION.pdf](REFLECTION.pdf), with [editable text](REFLECTION.md) |

Additional methodological guides, checks, source notices and historical documentation are collected in [support/](support/README.md). They are supporting evidence within this same repository, not separate submissions.

## Run the agent

Use Python 3.14.2. The checked platform is macOS ARM64.

```sh
python3 -m venv .venv
.venv/bin/python -I -m pip --isolated install --no-cache-dir --disable-pip-version-check -r requirements.txt
.venv/bin/python -I -m pip --isolated check
.venv/bin/python src/90_verify_delivery.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/88_serve_delivery_agent.py
```

Open http://127.0.0.1:8765/ for historical replay, `/audit` for audit records and `/experimental` for the visibly separate API experiment. Pass `--port 8766` if the default port is occupied. Stop the server with Ctrl+C. Historical replay and numerical verification require no external document downloads. The experimental section requires internet for new API captures and clearly identifies its weaker source checks.

CLI alternatives:

```sh
.venv/bin/python src/87_run_delivery_agent.py --list
.venv/bin/python src/87_run_delivery_agent.py --race-id 1121 --json
```

The agent supports the 48 admitted 2024–2025 GP after the model's fitting period. It rejects fitting-period and unsupported GP. These are historical replays of a frozen evaluation, not new independent predictions. The verifier writes/replaces `results/delivery_verification/numerical_check.json`; run records append under `results/delivery_agent_runs/`. Experimental captures use `data/experimental/runtime_cache/`, and trial forecasts use `results/experimental_forecasts/`. These writable outputs remain separate from protected study artifacts.

## Research design and result

The study admits 147 of 152 GP from 2019–2025: 56 training GP (2019–2021), 43 validation GP (2022–2023) and 48 final-test GP (2024–2025). The 2,938 driver/GP input rows include 441 podium labels in the separate labelled table. Historical predictors use 151 earlier GP /3,018 observations, including the five GP excluded as prediction examples. Their exclusion was evidence-driven, not based on prediction errors.

After a bounded pre-test search retained logistic regression C=1, both the momentum model and fitted qualifying-only reference were fitted on the same 99 development GP /1,980 rows. The model was fixed before the test was evaluated. Earlier completed test-era GP can supply later forecasts' lagged history when available by cutoff; parameters are never refitted during evaluation.

| Test metric | Momentum model | Qualifying-only model |
|---|---:|---:|
| Correct memberships out of 144 | 101 | 99 |
| Mean correct members per GP | 2.1042 | 2.0625 |
| Complete three-member podiums | 15/48 | 12/48 |
| Brier score | 0.06598104 | 0.06679893 |
| Log loss | 0.22007585 | 0.23387686 |

A hit is a selected driver belonging to the actual podium, regardless of order. The small gain does not establish general superiority or demonstrated future accuracy. Two dependent seasons, source limitations, missing ranks and cold starts constrain interpretation. Momentum measures recent results; it does not directly measure engine quality or offensive/defensive strategy. Weather and pit-stop information are not model predictors. See the [research plan](support/research_plan.md), [model description](support/docs/model_and_momentum.md) and [original final-test report](results/final_test_v2/report.md).

## Verification and errors

Sara checked official qualifying examples and independently recomputed membership metrics in Excel. The [manual-check record](support/docs/manual_checks_sara.md) separates her work from Codex's subsequent inspection. A separate [autonomous analysis](support/docs/guided_autonomous_comparison.md) started from the same raw files; its differing decisions, coverage and common-race results are documented without claiming a controlled guidance experiment.

A fresh-session [independent audit](results/independent_code_audit_v1/report.md) reproduced the stored metrics and identified a delivery cache defect. The [cache correction](support/docs/cache_fix_v5.md) preserves immutable seed snapshots and separates writable cache data. The original 39-test runtime suite checks refreshed-cache operation, HTTP replay/audit access, fresh-process replay, corruption rejection and all 958 saved model probabilities/selections. The current suite contains 44 tests, including the saved FIA-assisted trial and its offline replay. Numerical verification reconstructs all 44,070 feature values. [Verification scope and evidence](support/docs/verification.md) distinguishes fresh installations, later environment reuse, human checks and software tests.

The [error analysis](ERROR_ANALYSIS.md) covers workflow failures, corrections and fixed-model prediction errors. The [São Paulo 2024 case](support/docs/sao_paulo_2024_case_study.md) investigates a shared failure while distinguishing pre-cutoff information from realised race events. Test findings have not been used for further tuning.

## Data, original sources and rights

The seven `data/raw/` CSVs are unchanged RaceData inputs from Hugging Face revision `674c2f82601365640fcd9879928365b825291324`. Their exact bytes match the same publisher's CC0-labelled GitHub snapshot. [Third-party notices](support/THIRD_PARTY_NOTICES.md) identify that basis and the separate Jolpica data terms.

Official FIA documents, publication records and relevant Formula1.com information were consulted during development. Their original PDFs, cached pages, screenshots and full-text/OCR captures are not reproduced because general redistribution permission was not established. The package retains numerical snapshots, source references, 1,498 original fingerprints, all 152 admission decisions and original audit manifests. It rechecks numerical integrity and rebuilds features; it does **not** rerun the native-document audit. [Exact verification scope](support/docs/delivery_verification_scope.md) and [inclusion decisions](support/docs/redistribution_review.md) explain this distinction. Hashes detect changes relative to a record, not source truth, historical publication or publisher authenticity.

## Repository structure

```text
README.md                  Project overview and run instructions
src/                       Agent code and portable entry points
ERROR_ANALYSIS.md          Main error-analysis document
REFLECTION.pdf             Final one-page personal reflection
REFLECTION.md              Matching editable reflection text
support/                   Additional documentation and inspection code
  README.md                Index of supporting material
  research_plan.md         Research question, hypothesis and design
  data_dictionary.md       Fields, units, keys and missingness
  AGENTS.md                Consolidated project instructions
  docs/                    Verification, comparison, case study and history
  research_code/           Preserved original analysis/audit code for inspection
data/                      Unchanged inputs, numerical snapshots and manifests
models/                    Exact saved estimators
results/                   Unchanged study outputs and subsequent check records
tests/                     Runtime and integrity checks
web/                       Interface assets
requirements.txt           Pinned dependencies
```

Data, models, results and interface assets stay at their working paths because the runtime uses them. Original numerical reports and the autonomous snapshot retain their original bytes and layout as evidence. Current explanatory documents are grouped under `support/`; its index distinguishes preserved records from current instructions.

Repository edition v13 preserves the `submission_numeric_v5` runtime and the same scientific model/results. The final personal reflection is available as [PDF](REFLECTION.pdf) and [Markdown](REFLECTION.md). [Supporting documentation](support/README.md) provides the detailed verification and source scope.
