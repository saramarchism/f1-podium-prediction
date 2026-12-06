# Clean execution and packaged runtime

Two forms of execution evidence are retained: a fresh installation for the original runtime and the first document-free delivery, and later regression checks for the cache-safe runtime using that isolated environment. They are not represented as the same run.

On 2 December 2026, the original checked copy used a newly created Python 3.14.2 environment on macOS ARM64, with 19 pinned dependencies downloaded without pip cache. The 32 selected tests, all 48 historical replays, seven manifest-verification commands and actual server entry point passed after adding11 unchanged transitive imports missing from the first copy. The initial failure and correction remain recorded. [Original check records](../../results/clean_execution_v1), [historical narrative](archive/v5/clean_execution.md).

The first document-free delivery also received a fresh isolated dependency installation and 35 passing tests. The later cache correction used this existing isolated environment, with 39 passing tests and extracted-ZIP checks; it did not claim a new installation or another platform. [V4 records](../../results/delivery_release_v4), [v5 records](../../results/delivery_release_v5), [cache correction](cache_fix_v5.md).

## Current portable commands

Use the [README installation and startup commands](../../README.md). The portable entry points are `src/87_run_delivery_agent.py`, `src/88_serve_delivery_agent.py` and `src/90_verify_delivery.py`. Historical replay works from delivered numerical artifacts without external source downloads or a Desktop copy of the autonomous project. Only new experimental API updates need internet. The verifier writes/replaces `results/delivery_verification/numerical_check.json` and requires a writable output directory.

The numerical profile does not rerun omitted native documents or recreate original source collection/training. Original research scripts are supplied for inspection and may require the local evidence archive. The delivered runtime's39 tests include saved-probability replay, strict missing-history rejection, corruption-before-model-load, API cutoff/availability guards and separate HTTP routes. No public API response or prospective forecast was required by these checks.

The layout-only v7 edition retains all v5 runtime, model and numerical result bytes. Its own package/link/integrity receipts are recorded under `results/submission_documents_v6/`. Checks are scoped to the tested platform and recorded versions, not an assurance of all possible environments or live API availability.
