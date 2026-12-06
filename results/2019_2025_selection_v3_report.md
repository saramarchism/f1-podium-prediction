# Closed qualifying and podium selection: 2019–2025

Source-stage generator: `src/46_close_2019_2025_selection.py`, using the input admission and target checks from scripts 44–45. English presentation updated on 2 December 2026; the original report is retained privately. Numerical results, decisions, cutoff and frozen source files are unchanged. Historical-feature verification and modelling were completed later and have their own reports.

Calendar: 152 GP. Included: 147. Excluded with documented reasons: five. Pending decisions: zero. Driver/GP rows: 2,938. Positive podium labels: 441.

| Season | Calendar GP | Included | Excluded | Pending |
|---|---:|---:|---:|---:|
| 2019 | 21 | 20 | 1 | 0 |
| 2020 | 17 | 16 | 1 | 0 |
| 2021 | 22 | 20 | 2 | 0 |
| 2022 | 22 | 21 | 1 | 0 |
| 2023 | 22 | 22 | 0 | 0 |
| 2024 | 24 | 24 | 0 | 0 |
| 2025 | 24 | 24 | 0 | 0 |

## Final eight-case review

Qatar and Saudi Arabia 2021 were recovered: three independent reconstructions from actual lap timing and official durations agree. The first-lap duration is subtracted from its recorded crossing time; a two-second margin is applied and the result rounded down to the hour. Conservative lower bounds are 17:00 on 21 November and 20:00 on 5 December, both after qualifying publication. These are neither exact starts nor scheduled times. Post-race timing remains chronology-only evidence, excluded from predictive inputs.

Britain 2021 was recovered: the index displays 23:30, while the exact document page gives 23:36:04 (+02:00). Both precede the British end-of-day cutoff; the later bound also follows PDF issue at 22:35 British time. The discrepancy is retained and a conservative interval used only for the ordinary cutoff, never to establish the first instant of a late final. A 2020 typo in the cover’s weekend range does not replace the issue date and classification title, both 2021.

The five exclusions follow Sara’s preference to exclude unresolved evidence problems rather than introduce unsupported assumptions. They do not prove sporting classifications wrong or exhaust every possible archive. New evidence requires a new source-selection version; prediction errors never determine admission.

- **2022 United States Grand Prix**: The US event entry-list cover is dated 21 October, but its roster page says 28 October, after the 20–23 October event. The current PDF does not resolve whether this is a clerical date or a later file revision; no date is silently corrected.
- **2021 French Grand Prix**: No final qualifying version with a demonstrable publication is present in the reviewed official event index. A provisional table or an undated current final PDF cannot establish the agreed first-final/publication rule.
- **2021 Turkish Grand Prix**: Official native entry list has twenty names agreeing with the qualifying population, but the reviewed official index does not bind that roster to a pre-cutoff publication. Issue date alone is not public availability.
- **2020 Styrian Grand Prix**: No final qualifying version with a demonstrable publication is present in the reviewed official event index. A provisional table or an undated current final PDF cannot establish the agreed first-final/publication rule.
- **2019 Australian Grand Prix**: Official native entry list has twenty names agreeing with the qualifying population, but the reviewed official index does not bind that roster to a pre-cutoff publication. Issue date alone is not public availability.

## Scope at source-selection closure

This closure certifies qualifying/podium example selection, not historical features or model performance. All earlier GP, including the five excluded prediction examples, must still be considered as candidate history. That subsequent verification was completed separately in historical-values v1; see `results/historical_values_v1_report.md`.

No model metric, final-test tuning or split change was used in this selection. The original source-stage next step was historical verification and momentum; earlier-than-2019 expansion was optional and was not adopted for the final model.
