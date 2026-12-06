"""Audit fitted preprocessing and verification without running any predictions."""
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from zipfile import ZipFile

import joblib

AUDIT = Path(__file__).resolve().parent
ROOT = AUDIT.parents[1]
CANDIDATE = ROOT / "dist/sara_f1_submission_candidate"


def frozen_preprocessing():
    manifest = json.loads((ROOT / "data/freezes/2019_2025_final_model_v2.json").read_text())
    with (ROOT / "data/derived/2019_2025_momentum_features_v1.csv").open(newline="") as stream:
        development = [r for r in csv.DictReader(stream) if r["split"] in ("train", "validation")]
    result = {}
    for kind, field in (("chosen", "model_artifact"), ("reference", "reference_artifact")):
        path = manifest[field]
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != manifest["source_sha256"][path]:
            raise ValueError(f"Unverified model {path}")
        model = joblib.load(ROOT / path)
        if kind == "chosen":
            numeric = model
            columns = manifest["features"]
            if list(model.feature_names_in_) != columns:
                raise ValueError("Unexpected fitted feature names")
        else:
            transformer = model.named_steps["features"]
            numeric = transformer.named_transformers_["numeric"]
            columns = ["qualifying_position", "qualifying_position_missing"]
            if list(transformer.transformers_[0][2]) != columns:
                raise ValueError("Unexpected reference feature names")
        imputer = numeric.named_steps["impute"]
        scale = numeric.named_steps["scale"]
        estimator = model.named_steps["model"]
        if int(scale.n_samples_seen_) != len(development):
            raise ValueError("Scaler sample count differs from development")
        errors = {"median": 0.0, "mean": 0.0, "population_variance": 0.0}
        for index, col in enumerate(columns):
            raw = [float(r[col]) if r[col] else None for r in development]
            median = statistics.median(v for v in raw if v is not None)
            imputed = [median if v is None else v for v in raw]
            for key, observed, expected in (
                ("median", imputer.statistics_[index], median),
                ("mean", scale.mean_[index], statistics.mean(imputed)),
                ("population_variance", scale.var_[index], statistics.pvariance(imputed)),
            ):
                if not math.isclose(observed, expected, rel_tol=0, abs_tol=1e-10):
                    raise ValueError(f"{kind}: {col} {key} mismatch")
                errors[key] = max(errors[key], abs(float(observed) - expected))
        result[kind] = dict(columns=len(columns), samples=int(scale.n_samples_seen_),
                            max_absolute_differences=errors, model=type(estimator).__name__,
                            C=estimator.C, seed=estimator.random_state)
    return result


CACHE_PROBE = """
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import json
from delivery_integrity import verify_delivery
from experimental_feed import JolpicaFeed
from delivery_agent import DeliveryAgent

now = datetime(2026, 12, 2, 20, tzinfo=timezone.utc)
url = 'https://api.jolpi.ca/ergast/f1/2026.json?limit=100&offset=0'
payload = dict(MRData=dict(total='0', RaceTable=dict(Races=[])))

class MockResponse:
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        return False
    def read(self, size):
        return json.dumps(payload).encode()

agent = DeliveryAgent()
expected = verify_delivery()['files_sha256']['data/experimental/jolpica/index.json']
with patch('experimental_feed.urlopen', return_value=MockResponse()) as network:
    rows, records = JolpicaFeed(clock=lambda: now).table(2026)
    assert network.call_count == 1 and records[0]['source_url'] == url
for name, check in [('existing_replay_agent_guard', agent._verify_runtime), ('fresh_delivery_start', DeliveryAgent)]:
    try:
        check()
    except ValueError as exc:
        assert 'Delivered artifact changed: data/experimental/jolpica/index.json' == str(exc)
        print(name + ': ' + str(exc))
    else:
        raise AssertionError('Expected immutable-file check to reject updated cache index')
print('Original pinned index hash: ' + expected)
"""


def delivery_checks():
    with tempfile.TemporaryDirectory(dir=AUDIT, prefix="scratch_") as folder:
        scratch = Path(folder)
        # ZIP paths and types have already been checked by check_structure.py.
        with ZipFile(CANDIDATE.with_suffix(".zip")) as archive:
            archive.extractall(scratch)
        base = scratch / CANDIDATE.name
        verified = subprocess.run([sys.executable, "-B", "src/90_verify_delivery.py"],
                                  cwd=base, capture_output=True, text=True, check=True)
        proof = subprocess.run([sys.executable, "-B", "-c",
                                "import sys; sys.path.insert(0, 'src');\n" + CACHE_PROBE],
                               cwd=base, capture_output=True, text=True, check=True)
        return {"zip_numerical_verifier_stdout": json.loads(verified.stdout),
                "mocked_cache_refresh_stdout": proof.stdout.strip().splitlines()}


if __name__ == "__main__":
    print(json.dumps({"preprocessor": frozen_preprocessing(), "delivery": delivery_checks()}, indent=2))
