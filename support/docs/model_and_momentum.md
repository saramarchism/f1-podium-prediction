# Model and momentum

The final predictor combines two qualifying features with five driver and eight team historical statistics. The [data dictionary](../data_dictionary.md) gives every field and unit. The implementation uses median imputation, standardisation and logistic regression C=1, maximum 2,000 iterations and seed 42. The fitted qualifying-only model uses the same preprocessing approach and development population with its two qualifying features. A deterministic top-three ranking yields membership selections; the three probabilities need not sum to three and do not predict the podium order.

## Time-safe historical construction

For each target GP, `momentum.py` requires a historical version available by cutoff for every earlier calendar GP. It chooses the latest recorded available version; missing history, ambiguous versions and inconsistent ranks/statuses block construction. Current-GP outcomes cannot enter its own features. Historical flags retain the original audit's provenance, not a fresh native-document certification by the delivered runtime.

Driver statistics use the last five recorded entries for the same stable ID. Team recent statistics use the last five prior team GP in the current season; per-GP shares/means receive equal GP weight. Team season statistics use all earlier team GP of that year. Team history resets every season; new drivers/teams have explicit counts and missing means rather than invented zero finishing ranks. NC/DQ/DNS contribute unclassified observations with missing classified ranks.

## Selection and fitting

The initial comparison considered qualifying only, qualifying plus driver form, qualifying plus team form and their combination. A subsequently bounded pre-test search used seven fixed configurations, two original-training chronological folds and one validation challenger. The challenger failed its prewritten gate, retaining the combined logistic model. The selected model and reference were then fitted on 99 development GP /1,980 rows, before consuming the 48-GP test. [Original search report](../../results/model_search_v2/report.md), [model freeze](../../data/freezes/2019_2025_final_model_v2.json).

The original chronological partitions remain 2019–2021 training, 2022–2023 validation and 2024–2025 test. Earlier published test-era outcomes may inform later test forecasts as lagged history, with parameters fixed. No post-test tuning or source admission change was made.

## Results and interpretation

Momentum identifies 101/144 podium memberships versus 99/144 for the reference, with 15/48 versus 12/48 complete member sets. These are descriptive results for two dependent seasons; the gain is small. Probabilistic losses and complete-podium counts are distinct from the primary mean-hit measure. [Final report](../../results/final_test_v2/report.md) and [error analysis](../../ERROR_ANALYSIS.md) retain unfavourable examples and limitations.

The model does not measure offensive/defensive strategy or engine performance directly. Weather, pit stops and final-grid changes are not current-GP predictors. The separate experimental section reuses the saved model with weaker, explicitly labelled API inputs; synthetic software tests do not establish real future accuracy.

## Reproduction

Use the README's scripts87/88 for replay/server and script 90 for numerical verification. These reuse unchanged scoring helpers and saved models. Original modelling implementations are inspection copies under `support/research_code/`; they may require non-distributed development inputs. Running them is not required for delivered inference and must not be used to retune the consumed test. [Verification guide](verification.md).
