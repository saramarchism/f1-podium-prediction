# Momentum model: validation error analysis

Generator: src/68_analyze_momentum_validation.py.

Selected model: qualifying_driver_team. Correct podium memberships: 87 of 129 possible; mean 87/43 = 2.023256 per GP. All three members recovered in 11/43 GP. This does not measure exact order.

Compared with qualifying only: 9 GP improve, 3 worsen and 31 are unchanged. Total membership hits: 81 → 87. There are 42 missed podium drivers and 42 false positives.

The detailed CSVs list the named predicted/actual/missed drivers for every validation GP. These are descriptive prediction errors. No cause such as weather, strategy, retirement or model bias is assigned without separate evidence. Source admission and cutoff rules are not revised using them. Selecting the best variant on these same validation GP makes final-test evaluation necessary.

For Sara’s independent metric check: open validation_race_error_details.csv, independently count the intersection of predicted_members and actual_members for each GP, sum those counts and divide by the number of GP. Recompute the fraction with an intersection of three. The saved podium_hits column is a comparison value, not a substitute for that independent calculation. This automated script is not described as a completed human check.

Final-test predictions and performance remain untouched. Output hashes are recorded in error_analysis_summary.json.
