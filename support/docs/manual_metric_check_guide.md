# Independently checking the membership metrics

Status: Sara supplied the completed spreadsheet checks on 2 December 2026. See `support/docs/manual_checks_sara.md` for evidence, results and limits. These instructions explain the task; they are not a first-person reflection.

1. Open `results/final_test_v2/driver_error_details.csv` in Excel, importing it as UTF-8 with comma delimiters. The header plus 958 data rows should occupy rows 1–959.
2. Add `correct` in J1. In J2 enter `=E2*F2` and fill down to J959. Column E is `top3_pick`; F is `podium`. The product is one only when a selected driver actually finished on the podium.
3. Calculate `=SUM(J2:J959)`. This is the total number of correct podium memberships, not the number of entirely correct races.
4. Create a pivot from A1:J959: put `raceId` in Rows and **Sum of correct** in Values. Optionally add sums of `top3_pick` and `podium`; both should be three for every GP.
5. Count the GP rows, excluding the grand total. Divide total correct memberships by that count. Count GP with a sum of three and divide by the GP count for the complete-podium share. For a pivot in A3:D52, use `=COUNT(A4:A51)`, `=SUM(B4:B51)`, `=COUNTIF(B4:B51,3)`, then the corresponding ratios.
6. Repeat separately for `results/final_test_v2/reference_predictions.csv`, adding `correct` in the next free column G with the same `=E2*F2` formula. Never sum the two models together.

Expected comparison values, from `results/final_test_v2/summary.json` (generator 70): momentum 101/48 = 2.104166667 mean hits, 15/48 = 31.25% complete podiums; reference 99/48 = 2.0625 and 12/48 = 25%. They are comparison values, not a substitute for doing the calculation.

These metrics concern membership, not exact finishing order or accuracy across every driver row. They do not independently verify probability calibration, Brier/log loss or the sporting sources. Work in a separate workbook, save as `.xlsx` or `.xlsm`, and do not overwrite immutable prediction CSVs. A CSV export retains one sheet and displayed values rather than the multi-sheet formula/pivot structure.
