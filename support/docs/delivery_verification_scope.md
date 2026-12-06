# What was verified and what is included

## Native documents were consulted and are not reproduced

During development, official FIA classifications, publication records and relevant Formula1.com information were consulted and checked. Original PDFs, cached pages, screenshots and full-text/OCR captures are not reproduced because general redistribution permission was not established. This describes the material distributed, not a claim that the original checks were omitted.

The package preserves numerical inputs/history/features, exact saved models, original evaluation results, research code, source references/fingerprints,152 admission decisions,151 historical version references, human-check records, errors and the guided/autonomous comparison. Sources may later change or become inaccessible; a URL alone does not recreate an archived version.

## Distinct verification scopes

| Item | Original local full-audit environment | Delivered numerical profile |
|---|---|---|
| Native source bodies and original fingerprints | Retained and checked against original manifests | Bodies omitted; references/fingerprints retained in the catalogue |
| Numerical inputs/history/features and saved models | Original audited snapshots and fixed estimators | Exact same files and unchanged scoring implementation |
| Chronology and feature reconstruction | Original source review plus computational checks | Rebuilt from the same frozen numerical versions, with the strict engine |
| Historical replay |48 GP /958 model probabilities | Compared with all original saved probabilities and picks |
| Native contents and historical source publication | Original documented review | Not rerun or newly certified by the delivered runtime |

The current delivery retains runtime profile name `submission_numeric_v5`; its versioned file fingerprints include the saved-trial interface and final authored reflection. Scientific freezes remain unchanged. Entry points are `src/87_run_delivery_agent.py`, `src/88_serve_delivery_agent.py` and `src/90_verify_delivery.py`. The original full-audit verifier is not patched to ignore missing documents. Original manifests retain their original bytes as lineage and are not advertised as portable full-document re-audit commands.

Four corroborated provisional historical routes and the Britain 2021 dated-report route remain. The five excluded prediction examples remain in prior history. Original `certified` flags describe audit-origin provenance, not fresh source certification. Hashes detect changes relative to records; they do not prove source truth, publication time, publisher authenticity or legal rights.

## Inspecting the work

The Audit and evidence page exposes numerical integrity, the race decision ledger, source catalogue, current guides and independent review. [Verification](verification.md) distinguishes human checks, independent audit, clean installation, later regression tests and their limits. [Error analysis](../../ERROR_ANALYSIS.md) records failures and corrections; [the source notices](../THIRD_PARTY_NOTICES.md) distinguish source-specific rights.

Archived reports retain creation-time states. For instance, a frozen evaluation's human-check flag predates Sara's later completed Excel check. Current guides document the subsequent check without modifying historical result bytes. Historical documentation is explicitly separated under [the archive](archive/README.md).

## Experimental section

The optional API section is visually and scientifically separate. It reuses fixed estimators with weaker, disclosed source verification. Its gate checks prior-round coverage and entrant structural plausibility, not an independently reconciled complete entrant roster. Immutable seed snapshots remain protected; the writable runtime cache is separate and each captured body is hash-checked on read. No prospective accuracy is demonstrated by synthetic tests.

No numerical input, source admission, feature definition, fitting population, scientific parameter or stored prediction changed in the cache/documentation revisions. The test remains consumed; no further tuning is justified by its errors.
