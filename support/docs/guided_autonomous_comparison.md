# Guided and autonomous workflow comparison

## Question and design

Both workflows start from the same seven unchanged RaceData CSV files and predict Grand Prix podium membership after qualifying. Original-file hashes and the autonomous task prompt match the prepared handoff. Both can consult external sources and use the same nominal 2019–2021 training, 2022–2023 validation and 2024–2025 test seasons. Each method selects three members, not their finishing order.

The guided workflow is the existing iterative work with Sara. The autonomous workflow was run in a separate folder and is now retained as a [48-file snapshot](../../data/process_comparison/autonomous_run_2026_12_02). Its provenance records the initial prompt and one “continua” continuation; routine methodological choices were delegated. Its statement that the guided project was not consulted is self-reported: no full independent chat/tool transcript was supplied for this review.

This is a retrospective process comparison, not a randomised or matched-budget experiment. The autonomous instructions were written after the guided work and carry learned constraints, including the cutoff and temporal safeguards. The workflows differ in source access, recovery effort, feature definitions, selection criteria, fitting population and final refit. Their scores cannot isolate the causal effect of user guidance. No claim is made about which route used fewer tokens or less total effort.

## What this review actually checked

The original autonomous folder was read and copied without edits. All 48 retained files match their original bytes after the review; all 47 entries in its checksum inventory pass. Seven raw-input hashes match the guided originals, and the task matches the handoff. The autonomous `verify` command and all eight tests pass on the retained copy using Python 3.14.2. The tests include a tiny synthetic fitting example; no scientific model was retrained and no test scoring command was rerun.

Script81 (original local artifact not bundled; see the audit catalogue) independently recomputes membership metrics, Brier and clipped log loss from saved rows. It reconstructs all 200 autonomous probabilities directly from the saved coefficients and declared history equations, with maximum difference below 1e-12. This checks recorded numerical behaviour; it does not reconstruct the original training run or re-certify external source documents. Recorded freeze/test timestamps are consistent with the reported order but are not independently authenticated execution timestamps.

On shared driver keys, targets and qualifying ranks agree. Nine common GP have identical cutoffs; São Paulo 2024 differs by 20 seconds because the autonomous source uses minute precision. The audit found one roster difference, discussed below. Results, exact hashes and executed commands are in [the review outputs](../../results/guided_autonomous_comparison_v1/summary.json), [snapshot receipt](../../results/guided_autonomous_comparison_v1/snapshot_receipt.json), [executed checks](../../results/guided_autonomous_comparison_v1/executed_checks.json) and [calculation receipt](../../results/guided_autonomous_comparison_v1/calculation_receipt.json).

No live source requests, collection, model selection, scientific refitting, clean-environment installation or personal reflection were performed in this review. A possible missing-sentinel issue was checked against literal raw values and the stored audit counts; those counts agree, so it is not reported as a defect.

## Process and design differences

| Aspect | Guided workflow | Autonomous workflow |
|---|---|---|
| Eligible training / validation GP | 56 /43 | 41 /5 |
| Final fitting population | 99 development GP, 1,980 rows, including predeclared validation refit | 41 training GP, 817 rows; no development refit |
| Evaluated test | All 48 GP, 958 rows | 10/48 GP, 200 rows; partial status disclosed |
| Historical evidence | 151 prior GP, 3,018 entrant observations, version-aware | 48 first-final podium/participation snapshots; gaps disclosed |
| Driver form | Last five actual prior recorded observations, with rank/status information | Last five available verified appearances, smoothed podium rate and coverage fraction; potentially long calendar gaps |
| Team form | Current-season last-five-GP and season-to-date features, season reset | Smoothed season rate from available snapshots, season reset and coverage fraction |
| Source versions | Select historical values available by the prediction cutoff; later official corroboration cannot fill an earlier gap | Keep first-final podium permanently for lagged history, including a subsequently amended result |
| Reference | Fitted qualifying-only logistic model | Deterministic first three qualifiers |
| Candidate selection | Four fixed feature variants, then a bounded seven-configuration training-fold search and one validation challenger | Three fixed logistic candidates, selected on five validation GP |
| Runtime | Deterministic saved-model workflow with separate historical and experimental interfaces | Deterministic standard-library logistic model and CLI; no runtime LLM |
| Human verification | Sara's supplied Excel membership formulas/pivots, reviewed separately | No Sara manual check claimed; this later review is distinct |

The autonomous route explicitly delivers a partial result rather than hiding missing evidence. It supplies code, a pre-test specification, source decisions, named errors, a frozen model, tests and a usable CLI. Its loss to its own reference is reported. The guided route's broader source recovery and explicit user challenges on scope, efficiency and the pre-test improvement cycle are documented in [the error analysis](../../ERROR_ANALYSIS.md) and [preserved development record](development_error_log.md). The present comparison does not imply that every agent mistake was detected by Sara personally.

## Results on the same ten GP

All ten autonomous test GP are included in the guided test. Original saved selections are compared without reranking, changing parameters or choosing another model. The candidate pools have199 versus 200 observations because of Stroll in Spain 2025; he is selected by neither model/reference. Thus the original membership results below retain three picks and three actual members on the 199 shared driver rows. This shared subset was identified after test evaluation and is descriptive only.

| Ten common GP | Correct members /30 | Mean hits | Complete podiums |
|---|---:|---:|---:|
| Guided momentum model | 18 | 1.80 | 2/10 |
| Autonomous history model | 16 | 1.60 | 1/10 |
| Guided qualifying-only fitted reference | 19 | 1.90 | 2/10 |
| Autonomous first-three-qualifiers reference | 19 | 1.90 | 2/10 |

The guided model gains one member over the autonomous model in Canada 2024 and Abu Dhabi 2024, ties it in eight GP, and loses in none of these ten. Nevertheless, **both momentum/history models trail their respective qualifying references on this subset**. The two references happen to have identical selections here; they are different methods and are not assumed identical on other races.

| Probability metrics on exactly199 shared driver rows | Guided model | Autonomous model |
|---|---:|---:|
| Brier, lower is better | 0.07632040 | 0.07651711 |
| Log loss, lower is better | 0.26234579 | 0.26024804 |

The guided model has more correct selections and a slightly smaller Brier score; the autonomous model has slightly smaller log loss. There is no uniform dominance. Its originally reported Brier0.07614375 and log loss0.25916628 use200 rows and must not be directly compared with a199-row score. Restricting saved scores to the shared population is a post-hoc diagnostic, not a replacement official test result or a model-selection opportunity.

The guided full-test score remains101/144 over48 GP, not18/30. The autonomous full-test score remains16/30 over10 GP. Different test coverage prevents treating2.1042 versus 1.60 as a matched predictive comparison. No statistical superiority is established by either table.

[The common-race table](../../results/guided_autonomous_comparison_v1/common_race_comparison.csv) retains every selected driver ID and per-GP count. Both routes miss all three members at São Paulo 2024; that shared failure remains relevant in [the case study](sao_paulo_2024_case_study.md).

## Findings and adjudication

### A01: a pre-cutoff withdrawal was not applied

The autonomous roster retains Lance Stroll, driverId840, for Spain 2025 (raceId1153), while the guided roster excludes him. The official withdrawal report retained in the guided evidence is timestamped 31 May 2025 at 20:29 UTC, or 22:29 local, before both workflows' 23:59:59 local cutoff. The autonomous source-decision report records keeping the qualifying roster because the raw race row is absent; that is insufficient to address a known pre-cutoff withdrawal.

**Consequence:** one extra negative candidate,200 versus 199 common-race rows, and a different proper-score denominator. Stroll is not selected, so the recorded 16/30 hits and 1/10 complete podiums do not change merely by restricting saved scores to the shared rows. This review does not modify or refit the autonomous model. Evidence: [autonomous decision, line40](../../data/process_comparison/autonomous_run_2026_12_02/reports/data_source_decisions.md), dated original withdrawal capture (original local artifact not bundled; see the audit catalogue), and the row-level snapshot. Classification: confirmed roster/cutoff inconsistency, medium consequence.

### A02: “recent” history is a sparse observed subset

Only 48 history snapshots are available across seven seasons. Before Canada 2024, the team's season feature sees Japan alone despite eight earlier calendar rounds. Norris's and Pérez's five available driver appearances span12 June 2022 to 7 April 2024. [The reconstructed history traces](../../results/guided_autonomous_comparison_v1/autonomous_history_traces.json) verify these dates.

This agrees with its written formula and disclosed limitation; it is not a hidden arithmetic error or evidence of look-ahead. However, the variables measure performance on observed archive snapshots, not the latest five actual races or a complete current season. Coverage fractions do not recover missing performance. The source-recovery pattern can make omissions non-representative. Classification: major methodological limitation, acknowledged by the autonomous author. Do not repair it using the guided data and still label the result an untouched autonomous run.

### A03: exceptional cutoff precision differs

For same-day São Paulo 2024, the autonomous cutoff is 10:31:00 local; the guided exact document-node cutoff is 10:31:20. A minute-only listing represents limited precision and does not establish an exact first-final availability at the minute's beginning. The autonomous normaliser and same-day function return that point estimate rather than an uncertainty interval.

This review finds no changed qualifying ranks/targets or a prior historical snapshot crossing that20-second gap. It does not claim that correcting the timestamp would recover the podium or change model scores. Classification: timing-precision concern, with no demonstrated numerical effect here. A future repair should obtain precise publication evidence or conservatively handle the minute interval while proving it precedes actual start.

### A04: compact evidence supports offline arithmetic, not full source reconstruction

The autonomous archive retains parsed/indexed facts, source URLs and some retrieval hashes, but not the complete native PDF/HTML corpus used during preparation. Its own report states that indexed tables generally lack underlying PDF-byte hashes and that seven test podiums were externally corroborated only after scoring. All shared targets now match the guided frozen ones; this does not retroactively strengthen the original source proof.

The eight tests and hash inventory do not certify every classification or source's historical availability. Code inspection shows strict prior-date/publication filtering and train-only standardisation, but source completeness and archive chronology were not independently rebuilt in this review. The first-final-only history policy is also materially different from latest-available versions: Hungary 2021 intentionally retains Vettel's original podium for later history. That is a declared feature choice, not future leakage, and must not be described as updated final classification form. Classification: source-reproducibility and interpretation limitations.

## What the comparison supports

The autonomous workflow can organise and implement a bounded, reproducible partial analysis with explicit limitations. The guided workflow achieved much greater verified coverage, a more complete historical feature set and documented human checks. Important limitations survive in both, including the São Paulo 2024 failure and small, metric-dependent predictive differences. This does not prove that user guidance alone caused the coverage or score difference.

For reliance on coding agents, the concrete lesson is to inspect denominators, candidate populations, historical coverage and timing evidence as well as a reported score. Eight passing tests did not expose the Stroll issue or make sparse history complete.

The original autonomous run remains unchanged as process evidence, with separate source and data notices. Neither consumed test is available for further model selection. The standalone partial analysis is not a second independently validated production agent.

The portable numerical checker is `src/90_verify_delivery.py`; it includes the preserved common-race membership comparison. The original comparison generator is available at [research_code/81_compare_guided_autonomous.py](../research_code/81_compare_guided_autonomous.py) for inspection and needs its original development dependencies. It is not the portable startup command. Current [verification](verification.md) and [inclusion decisions](redistribution_review.md) distinguish those scopes.
