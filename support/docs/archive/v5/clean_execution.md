# Clean-environment execution check

## Result and scope

On 2 December 2026, the current historical agent and separate experimental interface ran successfully from a new temporary project copy and a newly created Python 3.14.2 virtual environment on macOS ARM64. All 19 pinned dependencies in `requirements.txt` were downloaded with pip's cache disabled. System site packages and the user site were disabled; the observed NumPy, pandas, scikit-learn, joblib and pypdf paths all point inside the new environment. `pip check` reports no broken requirements.

This verifies the selected runtime/frozen-evidence copy on the observed platform. It is not a test of another operating system, a complete reconstruction of source collection/model training, a full legacy development-suite run, or the final GitHub/ZIP package. The optional public feed was not queried; only synthetic fixtures and local HTTP were used after dependency installation. No scientific model was fitted or selected again, and the consumed test was not reopened for tuning.

## Copy construction

Script82 (original local artifact not bundled; see the audit catalogue) follows the frozen current agent and final-test manifests recursively, adds current entry points/selected regression files and includes local Python imports and literal dynamic-import dependencies. It copies regular files rather than symlinks. No original virtual environment, user cache, assignment email, private brief, credentials or private archive is copied. The same system Python/standard library is used to create the new virtual environment; the interpreter itself is not rebuilt.

The initial copy contained 1,513 files and 411,542,726 bytes. One packaging failure exposed 11 missing transitive code imports, bringing the checked copy to 1,524 files. The [initial receipt](../results/clean_execution_v1/copy_receipt.json) and [code supplement](../results/clean_execution_v1/code_dependency_supplement.json) preserve both stages. All initial files remain unchanged; only missing code was added. The large size is primarily retained official-source evidence needed by current hash checks. It is not permission to redistribute that evidence or a recommendation to publish the entire working folder.

The temporary location is recorded in the receipt. Final submission code must use repository-relative paths; no external Desktop folder or old environment is needed by the tested runtime.

## Actual checks

| Check | Observed result |
|---|---|
| New environment and19 exact dependency versions | Installed successfully without the old environment or pip download cache; package locations and `include-system-site-packages=false` inspected |
| Seven README manifest-verification commands:46,65,66,69,70,77,79 | All pass after the code-copy dependency fix; existing frozen branches verify hashes rather than retraining or rescoring |
| CLI list | All 48 supported 2024–2025 GP listed |
| CLI replay and rejection | Bahrain2024 returns the saved probabilities/selections; a training-period request is rejected with exit code 2 |
| English agent tests | 11 pass, including all 48 GP /958 probabilities and selections compared with frozen pre-label outputs |
| Experimental tests | 17 pass using synthetic data, source-time/missing-data guards and separate HTTP routes; no actual future forecast |
| Fixed-error diagnostic tests | Four pass, including duplicate keys, invalid probabilities, incomplete podium population and clipping |
| Error-analysis reproduction | Summary, per-GP table, 86-error table and generated report are byte-identical to the existing descriptive outputs |
| Real server entry point | Starts from a different working directory; both pages/assets and48-GP API load; saved-model prediction and rejection endpoints work; temporary server is stopped |
| Frozen integrity | Original scientific files and copied frozen bytes unchanged |

In total, the selected regression profile has **32 passing tests**. This does not replace or relabel the earlier166-test release log. Local HTTP tests do not constitute a new browser visual review. The live-server smoke check deliberately avoids experimental feed endpoints requiring public data.

Evidence: [initial checks](../results/clean_execution_v1/initial/checks.json), [resolved command46 check](../results/clean_execution_v1/dependency_fix/checks.json), [actual-server requests](../results/clean_execution_v1/server_smoke.json), [installed versions](../results/clean_execution_v1/installed_packages.txt) and [installation log](../results/clean_execution_v1/installation.log). The check runner is script83 (original local artifact not bundled; see the audit catalogue); the actual-entry-point test is script84 (original local artifact not bundled; see the audit catalogue).

## Packaging error found and corrected

The original clean-copy recipe followed hashes and copied runtime helpers, but did not follow every older script's import chain. The README's selection verifier46 imports44, which imports33 and further helpers even when only checking an existing freeze. The first run failed with a missing `src/33_audit_2025_season.py`; other 15 top-level checks passed.

The fix expands the copy recipe through local imports and literal dynamic-import filenames. Eleven unchanged Python source files were added. Only the failed verifier was rerun and passed. No frozen script or source was rewritten to make the check pass, and already passing model/replay tests were not repeatedly run. The initial failure is retained, not replaced by a success-only log. Future publication packaging must reuse this dependency closure rather than copying only visible UI files or only manifest-listed code.

## Installation and verification commands

For a complete checked delivery copy containing the required files, use Python 3.14.2:

```sh
python3 -m venv .venv
.venv/bin/python -I -m pip --isolated install --no-cache-dir --disable-pip-version-check -r requirements.txt
.venv/bin/python -I -m pip --isolated check
.venv/bin/python src/75_run_prediction_agent.py --list
.venv/bin/python src/75_run_prediction_agent.py --race-id 1121 --json
.venv/bin/python src/78_serve_separate_sections.py
```

Open `http://127.0.0.1:8765/` and `/experimental`. If the port is occupied, pass `--port 8766`. The historical path works without external data requests; updates through the optional experimental path need internet and retain the weaker-source disclosures.

Run the selected clean-copy regression profile with:

```sh
.venv/bin/python -m unittest discover -s tests -p test_english_agent.py -v
.venv/bin/python -m unittest discover -s tests -p test_experimental_forecast.py -v
.venv/bin/python -m unittest discover -s tests -p test_fixed_error_description.py -v
.venv/bin/python src/80_describe_fixed_test_errors.py
```

The full development archive contains additional historical tests that need their own older inputs. Do not equate this selected copy with that archive or run collectors against retained evidence. The separate autonomous project does not need to be on the Desktop to use the main agent; its review has a retained local snapshot and a separately scoped reproduction command.

## Remaining delivery work

Build the final repository from an explicit inclusion list, resolve data/source redistribution, review file sizes and English presentation, and verify the actual final ZIP against that list. Add the required reflection only with Sara's own account. This clean-environment result does not claim that those delivery tasks are complete.
