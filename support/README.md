# Supporting documentation

The four main components are visible at the repository root: [README](../README.md), [code](../src/), [error analysis](../ERROR_ANALYSIS.md) and [personal reflection](../REFLECTION.pdf). This folder collects optional depth and evidence; it is included in the same repository and ZIP.

## Method and data

- [Research plan](research_plan.md): question, hypothesis, chronological splits and interpretation.
- [Data dictionary](data_dictionary.md): every raw/derived CSV field, units, keys, missingness and historical JSON semantics.
- [Consolidated agent instructions](AGENTS.md): scientific and engineering safeguards; an English handoff summary rather than a fabricated original transcript.
- [Model and momentum](docs/model_and_momentum.md): lagged driver/team statistics, preprocessing and fixed-model selection.

## Checks, comparison and interpretation

- [Verification map](docs/verification.md): what was checked, how, against what and the limits of each check.
- [Sara Marchi's actual checks](docs/manual_checks_sara.md) and [spreadsheet method](docs/manual_metric_check_guide.md).
- [Guided/autonomous comparison](docs/guided_autonomous_comparison.md): actual separate run, decisions and common-race results; not a controlled causal experiment.
- [Independent audit](../results/independent_code_audit_v1/report.md), [original findings](../results/independent_code_audit_v1/findings.json) and [cache correction](docs/cache_fix_v5.md).
- [Clean execution](docs/clean_execution.md), including the distinction between fresh installation and later reuse of the isolated environment.
- [São Paulo 2024 case](docs/sao_paulo_2024_case_study.md): shared failure and pre-cutoff information versus hindsight.

## Sources and evidence

- [Verification scope](docs/delivery_verification_scope.md): native publications consulted during development and omitted from distribution; numerical checks do not rerun their audit.
- [Inclusion decisions](docs/redistribution_review.md), [third-party notices](THIRD_PARTY_NOTICES.md), [experimental data notice](EXPERIMENTAL_DATA_NOTICE.md) and [publisher CC0 dedication](LICENSES/RaceData-CC0-1.0.txt).
- [152-GP decision ledger](../data/delivery/race_decisions.csv), [original artifact catalogue](../data/delivery/original_artifact_catalogue.csv) and [original lineage](../data/delivery/lineage.json).
- [Development error record](docs/development_error_log.md) and [historical documents](docs/archive/README.md). Creation-time states and original paths remain historical, not current instructions.
- [Original research code](research_code/README.md) for inspection; some scripts require original dependencies, layout and the omitted source archive. Portable entry points remain under root `src/`.

Original numerical study reports, independent audit outputs and the autonomous snapshot remain in `results/` and `data/` with their original bytes and working paths. They are evidence artifacts, not additional standalone deliverables. [Layout mapping](layout_map.json) records every moved file. No model, source decision, feature or stored prediction changed. The final personal reflection is included as PDF and matching Markdown.

## Issued prospective example

[Abu Dhabi 2026 trial](prospective_trial/README.md): immutable original forecast, source metadata, captured API bodies and numerical qualifying inputs. Open it from the experimental page; offline computational verification is distinct from a new forecast or a native-document audit.

The error analysis also records the API availability and roster-parser issues encountered before this forecast. The final personal reflection is included at the repository root; no outcome-based accuracy claim is made.
