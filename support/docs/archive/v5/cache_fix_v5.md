# Cache safety revision — v5

4 December 2026. Engineering correction following independent audit finding D01. The audit is retained unchanged under `results/independent_code_audit_v1/`; its high-severity finding concerns the previous v4 delivery, not the numerical validity of the frozen scientific results.

## Cause and correction

V4 pinned the same experimental index that ordinary API refreshes legitimately rewrite. A calendar refresh could therefore block historical replay, audit access and a new process startup. V5 retains the bundled seed index and response bodies as immutable, fingerprinted artifacts. `DeliveryFeed` initializes a separate writable store at `data/experimental/runtime_cache/jolpica/`; only this store is updated. The delivery server explicitly injects this feed into the experimental section. Existing runtime stores are never silently reseeded, so corrupted captures are exposed rather than replaced. Each body remains checked against its recorded hash on read, with a content-addressed filename check. Existing retrieval-time, cutoff, pagination and request limits remain unchanged.

This is not a relaxation of model, scientific dataset, original evidence or saved-result integrity. Those fingerprints remain enforced before model loading and during replay. Mutable runtime records are not included in the ZIP or immutable delivery fingerprint. Their hashes detect inconsistency against their metadata; they do not prove an API response's truth or independently certify its capture time.

## Regression scope

`tests/test_delivery_cache.py` exercises a successful mocked calendar refresh through HTTP followed by historical replay and audit access, and starts a fresh interpreter to check replay and reuse of the refreshed store. It checks immutable artifact hashes before/after, rejects corrupted runtime bodies and invalid snapshot filenames, retains the late-fetch gate and checks immutable corruption rejection before model loading. Tests use synthetic responses and never contact the public API.

The existing candidate suite additionally replays all 48 GP /958 saved model probabilities and selections without fitting. Script90 reconstructs all 44,070 feature values and recalculates the saved 101 versus99 membership hits. Release receipts record actual check outcomes; test descriptions alone do not claim a completed run. The old v4 ZIP is retained with SHA-256 `05fb0a059ddcf6b77c76a43d404d747c1732c28bb54f760d5641db608e5e61c9`.

## Other audit observations

W01's progress wording now says numerical artifacts. The verifier's receipt-write behavior is disclosed in the v5 README (W03). R01's dated-report provenance and R02's experimental entrant-roster limitation remain explicit: they are not claimed resolved by this cache fix. The original source decisions, historical values, features, model parameters and consumed-test results are unchanged. The review was independent but not blind, as its report explains. No new prospective accuracy claim is made. Reflection and final publication remain separate steps.
