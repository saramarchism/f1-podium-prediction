# Formula 1 podium membership

**Partial analysis.** The frozen logistic model scored 16 of 30 possible podium hits across ten evidence-eligible 2024–2025 Grand Prix races. The top-three qualifying reference scored 19. The model averaged 1.60 hits per race and got all three drivers right once. The reference averaged 1.90 and got all three right twice. The model's Brier score was 0.07614 and its binary log loss was 0.25917. Evidence gaps excluded 38 of the 48 planned test races.

Start with the [pre-test specification](reports/pre_test_spec.md), [data and source decisions](reports/data_source_decisions.md), and [named error analysis](reports/error_analysis.md). The [event coverage](outputs/event_coverage.csv), [held-out per-race predictions](outputs/test_predictions.csv), [driver probabilities](outputs/test_driver_probabilities.csv), [held-out metrics](outputs/test_metrics.json), and [frozen model and candidate scores](outputs/model_frozen.json) are machine-readable. Stable driver IDs decode through `data/raw/drivers.csv`.

## Verify and predict

Run from the project directory with CPython 3.14.2. The offline workflow has no third-party packages.

```sh
python3 -m unittest discover -s tests -v
python3 src/run.py verify
shasum -a 256 -c reports/artifact_hashes.sha256
python3 src/predict.py --list
python3 src/predict.py --race-id 1096
```

Race 1096 is 2022 Abu Dhabi, after the 2019–2021 fit. The CLI loads the fixed coefficients and evidence-backed roster, applies date-gated history and prints three drivers, their marginal probabilities, the qualifying reference and document provenance. It validates the race ID, evidence eligibility and model-fitting period. The runtime is deterministic Python.

## Reproduce the offline analysis

Use a fresh scratch copy so the recorded freeze and run remain available. This reads the bundled evidence facts and the original inputs. Network access is unnecessary.

```sh
run_dir="$(mktemp -d ./repro.XXXXXX)"
cp -R src tests data evidence "$run_dir/"
cp input_manifest.json "$run_dir/"
mkdir "$run_dir/reports" "$run_dir/outputs"
cp reports/pre_test_spec.md "$run_dir/reports/"
(
  cd "$run_dir"
  python3 src/audit.py
  python3 -m unittest discover -s tests
  python3 src/run.py coverage
  python3 src/run.py freeze
  python3 src/run.py test
  python3 src/run.py verify
)
cmp outputs/test_metrics.json "$run_dir/outputs/test_metrics.json"
cmp outputs/test_predictions.csv "$run_dir/outputs/test_predictions.csv"
cmp outputs/test_driver_probabilities.csv "$run_dir/outputs/test_driver_probabilities.csv"
```

Freeze and run records contain execution timestamps, so those records reflect the reproduction date. The code enforces one recorded held-out evaluation per output directory. The supplied run was frozen at 11:30:02 UTC and scored at 11:30:07 UTC on 2 December 2026.

The provenance collector and PDF reconciliation tools are under `src/`. Evidence reconstruction from primary PDF bytes requires reacquiring permitted public files or using an existing cache, as well as pinned optional dependencies and macOS Vision for scans. The original source server returned HTTP 429 during collection. For the completed run and its included races, the compact evidence extracts are sufficient. See [run provenance](reports/run_provenance.md) for collection steps, tool metadata and access limitations.
