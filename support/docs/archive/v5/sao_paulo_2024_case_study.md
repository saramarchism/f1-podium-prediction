# São Paulo 2024: a shared prediction failure

## Purpose and scope

RaceId1141 is the only GP where both fixed methods select zero actual podium members. It is one race scored by two methods, not a series of unsuccessful attempts to retune the same event. This case was chosen after test evaluation and is an explanatory case study, not a prespecified experiment. No model, source admission, cutoff or scientific result changes.

The notes below can inform Sara's eventual reflection, but are not a first-person reflection or an account of feelings/learning she has not expressed. Sources were consulted on 2 December2026. Contemporary report dates are not treated as proof that a retrieved page version existed before our prediction cutoff. External reports here are post-hoc explanatory evidence only.

## What the frozen model saw and predicted

The following values come from the frozen momentum features and final prediction tables, joined on raceId/driverId. Qualifying position is distinct from the eventual starting grid. Displayed probabilities are rounded; they are independent podium-membership probabilities, not probabilities for the complete three-driver combination.

| Driver | Qualifying position | Momentum probability | Reference probability | Momentum selected | Actual podium member |
|---|---:|---:|---:|---|---|
| Lando Norris | 1 | 77.13% | 72.58% | Yes | No |
| George Russell | 2 | 49.91% | 61.68% | Yes | No |
| Charles Leclerc | 6 | 39.93% | 18.01% | Yes | No |
| Max Verstappen | 12 | 7.11% | 1.10% | No | Yes |
| Esteban Ocon | 4 | 8.82% | 37.29% | No | Yes |
| Pierre Gasly | 15 | 0.31% | 0.25% | No | Yes |

The reference selects Norris, Russell and Tsunoda; momentum replaces Tsunoda with Leclerc. Both miss Verstappen, Ocon and Gasly. Alpine's recent and season-to-date podium rates are zero in the features used for both its drivers. Ocon's own recent podium rate is also zero; Leclerc's is0.8. The Ocon/reference probability difference and those inputs are directly observed. They suggest a tension between strong qualifying and weak prior performance, but do not by themselves isolate a causal feature contribution or prove how a different model would perform.

Reproducible project evidence: [all-race selections](../results/final_error_analysis_v1/per_race.csv), [prediction details](../results/final_test_v2/driver_error_details.csv), [reference predictions](../results/final_test_v2/reference_predictions.csv), [frozen features](../data/derived/2019_2025_momentum_features_v1.csv). The companion [evidence record](../results/final_error_analysis_v1/sao_paulo_case_evidence.json) stores selected rows and their source hashes separately from script80 outputs.

## What happened, according to official accounts

**Qualifying context:** the FIA describes wet conditions and five red flags. Verstappen's Q2 opportunity to improve ended with a late interruption; he qualified12th, while Ocon qualified fourth and Gasly15th. The report distinguishes Verstappen's qualifying position from his expected17th grid position after a penalty. A disrupted session can therefore be an imperfect measure of underlying race pace. That last statement is an analytical inference, not a tested correction to this model. [FIA qualifying report, 3 November2024](https://www.fia.com/news/f1-norris-claims-pole-dramatic-wet-qualifying-sao-paulo-verstappen-qualifies-12th).

**Race developments:** the official F1 report describes changing rainfall, Russell and Norris stopping as a VSC ended, and Ocon, Verstappen and Gasly remaining out. A Colapinto crash led to a red flag on lap32, during which tyres could be changed. This sequence benefited drivers who had not yet stopped. It is evidence of the realised sequence, not proof that their teams could reliably anticipate it before the race. [F1 race report, 3 November2024](https://www.formula1.com/en/latest/article/verstappen-wins-chaotic-sao-paulo-grand-prix-after-stunning-recovery-from.1DIc8pzRmGbC3jHJmvtBi1).

**Execution also mattered:** the FIA records Verstappen's early recovery, a later pass on Ocon after a restart, and Ocon/Gasly retaining podium positions. The result cannot be reduced to one lucky interruption or a generic permanent team-strategy label. [FIA race report, 3 November2024](https://www.fia.com/news/f1-vestappen-takes-stunning-sao-paulo-win-p17-grid-alpine-score-double-podium).

## Information available in principle versus hindsight

| Candidate information | Relationship to the prediction cutoff | Legitimate future use |
|---|---|---|
| Wet/disrupted qualifying and its red-flag count | Events already observed during qualifying, but not features in our current model. An actual future dataset would need timestamped, consistently defined evidence across events. | Candidate context variables, with a prewritten development/evaluation plan. |
| Race-weather forecast | Only a forecast issued before cutoff qualifies. Observed race rainfall or a historical weather record retrieved later is not an archived forecast. No such forecast archive is certified by this case study. | Explore availability first; do not silently substitute realised weather. |
| Later VSC, red flag, crashes and exact pit timing | Realised after cutoff and unavailable as same-race predictors. | Explain errors retrospectively or model uncertainty/scenarios; never insert these realised events into pre-race inputs. |
| A team's actual decision to remain out | An action during this race, affected by evolving conditions. It is not evidence that an offensive/defensive strategy category was known beforehand. | A separate sequential live-race decision problem, or carefully lagged historical descriptors with validated definitions. |

## Implications for a later project version

1. **Check whether qualifying context improves generalisation.** Pre-race-observable wet/disrupted-session flags could help distinguish an ordinary position from a session affected by interruptions. Their benefit is a hypothesis; this case does not establish it.
2. **Examine the balance between recent form and unusual qualifying performance.** Alpine illustrates why weak recent performance should not be mistaken for impossibility. Any revised momentum definition, interaction or model would require a new version and evaluation plan. The current two-method difference is not a feature ablation.
3. **Communicate uncertainty alongside the three selections.** Low assigned probabilities still allow surprising outcomes, while three deterministic picks can appear more certain than the evidence supports. A future study could examine calibration and scenario robustness across a broader set of races. This case alone is insufficient to set an uncertainty threshold or claim underconfidence/overconfidence systematically.

All three are proposals, not implemented improvements or guarantees of recovering this podium. They should be investigated on development data and assessed on genuinely new, untouched races; the consumed2024–2025 test cannot become another model-selection set while retaining its independent-test status. Keep this failure in reported coverage rather than excluding it because it was difficult.

## Reflection discussion points, deferred

Potential questions for Sara at the final reflection stage: Which assumptions did the case reveal? What could additional data reasonably address? Which in-race events remain uncertain at the forecast moment? What does this change about how much weight to place on an agent's confident-looking ranking? These are prompts for her actual account, not answers attributed to her.
