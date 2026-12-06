# Verified historical values — v1

Generator: src/65_freeze_verified_history.py.

Historical coverage: 151 prior Grand Prix, 3018 entrant observations; zero unresolved value-availability events. The final GP of 2025 is not needed as prior history for any prediction. Qualifying/target selection remains 147/152 GP.

## What is frozen

Only historical driver/team identity, printed numeric rank or explicit NC/DQ/DNS, provenance and conservative availability times. No current-race outcome enters its own predictors. Known rank revisions are applied before their first applicable prediction. All rows from each GP retain one version and one chronological cutoff.

## Explicit source routes

- Standard cases: native FIA final plus indexed publication, independent entrant verification and resolved indexed notices.
- Britain 2019, Italy 2019, Russia 2019 and Mexico 2024: exact already published FIA provisional rank/status values, independently matching all twenty official final F1 entries. These source PDFs remain provisional. A later final never fills or changes an earlier missing value.
- Britain 2021: full dated FIA race report proves the twenty rank/status values were public; supplied native final and current official F1 result independently agree. Final-PDF publication minute is not claimed. The later Red Bull review was dismissed before Hungary.
- Japan 2019: full revised FIA Doc 51 image on dated FIA announcement.
- USA 2022: original native FIA Doc 62 plus dated official reversal, with all twenty reconstructed ranks independently matching the current official F1 result. No updated native PDF is claimed.
- Three withdrawn drivers have separately sourced DNS rows, explicitly distinguished from printed FIA rows.

## Limits

The freeze certifies historical values within the reviewed official-source corpus. It does not assert that every GP has a located final FIA PDF, that provisional documents became final, or that every unindexed communication has been discovered. The original source documents and failed HTTP 429 attempt are retained. The frozen qualifying policy is unchanged. Final-test performance was not inspected.

Next: build as-of momentum from this version, validate season reset/cold starts and source timing, then compare the enhanced model on validation.
