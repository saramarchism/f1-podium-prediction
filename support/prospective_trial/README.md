# Abu Dhabi 2026: prospective experimental forecast

This is a separately recorded live-use experiment, not part of the frozen historical test. It uses official FIA final qualifying positions and the fixed project model with experimental current-season API history. No outcome is used or reported here.

## Timing and sources

- Actual forecast issuance: **2026-12-06T09:37:04.599081+01:00** (Italy).
- Information cutoff: **2026-12-05T20:59:59.999999+01:00** (Italy).
- FIA final qualifying: Document 43, displayed publication 05 December 2026 at 19:35 CET. The recorded publication timestamp uses the end of that minute as a conservative bound, not an invented exact second.
- Native PDF issue time 22:33 Abu Dhabi is distinct from the index publication time. The final PDF and index were acquired on Saturday before the information deadline.
- The10 recorded source acquisitions all precede the cutoff;7 distinct API bodies are retained here. Native FIA PDFs/HTML remain in the private source archive because general redistribution permission was not established.
- Historical extension: the final 2025 GP and all 22 prior 2026 GP, alongside 151 originally verified historical GP. Team season momentum uses 2026 only; driver form uses prior recorded entries.

## Predicted podium membership

| Driver | Model podium-membership probability | Qualifying position |
|---|---:|---:|
| Andrea Kimi Antonelli | 79.00% | 2 |
| George Russell | 61.22% | 3 |
| Max Verstappen | 54.28% | 4 |

These are three selected members, not a finishing-order prediction. Individual model probabilities need not sum to three and are not demonstrated calibrated probabilities for 2026. A single future race does not validate general performance.

## Protocol and engineering record

Jolpica qualifying was unavailable when the alternative route was authorised, before scoring. The FIA final and official race-eligible entry list were reconciled by normalized names and constructors with stable historical IDs. Car numbers were not identity keys; the Kimi/Andrea Kimi spelling difference was explicitly mapped. Starting-grid information was not used.
The first roster parser omitted NZL and therefore found 21 rather than 22 entrants. The population guard stopped the run before inference. Adding the missing nationality token restored Liam Lawson; eight source-bridge tests pass, including the NZL/reserve boundary, provisional rejection, source corruption and cutoff guards.
A preparatory helper also imposed a stricter issue-before-cutoff condition. This was corrected to the existing runtime distinction between information cutoff and computation time: all used sources remain frozen before the Saturday cutoff, while issuance is recorded at its actual Sunday morning time before scheduled race start. The earlier helper is retained privately. The forecast was not issued on Saturday and is not backdated.
The target qualifying evidence was reviewed against the native final and entry list. New historical API values still have weaker status/roster verification than the main FIA-audited core. No fixed scientific parameter, source admission in the main study, feature definition or consumed-test result changed.

## Reading the evidence

- `forecast_as_issued.json`: exact unchanged issued record, with all 22 scores, inputs, contributing versions and source timestamps.
- `qualifying_numerical_inputs.json`: factual transformed qualifying inputs and identity reconciliation; not a native publication mirror.
- `source_metadata.json`: endpoint/document URLs, capture times and fingerprints, with native-body omissions disclosed.
- `api_snapshots/`: exact API bodies used; `code/`: the separate input bridge and runner.
- `receipt.json`: file fingerprints and unchanged scientific artifact checks. Hashes/local timestamps are provenance, not external time attestations.

API material is credited to Jolpica-F1 (https://api.jolpi.ca/ergast/f1), under its API-data CC BY-NC-SA 4.0 terms (https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md; https://creativecommons.org/licenses/by-nc-sa/4.0/). Bodies are unchanged; endpoint/time/hash are retained. The API terms do not blanket-relicense unrelated code or FIA publications.

Any later race-outcome comparison must be recorded separately and must not rewrite this issued forecast.
