"""Issue v5 from the preserved audited v4 ZIP; never change scientific artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'dist/sara_f1_submission_candidate.zip'
DEST = ROOT / 'dist/sara_f1_submission_v5'
OUT = ROOT / 'results/delivery_release_v5'
PROFILE = 'data/delivery/profile_v5.json'
OLD_SHA = '05fb0a059ddcf6b77c76a43d404d747c1732c28bb54f760d5641db608e5e61c9'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def refresh():
    path = DEST / PROFILE
    profile = json.loads(path.read_text())
    profile['files_sha256'] = {str(p.relative_to(DEST)): sha(p) for p in sorted(DEST.rglob('*'))
        if p.is_file() and p != path and not {'.venv', '__pycache__'}.intersection(p.parts)
        and not str(p.relative_to(DEST)).startswith(('data/experimental/runtime_cache/', 'results/delivery_agent_runs/',
            'results/experimental_forecasts/', 'results/delivery_verification/'))}
    write(path, profile)
    return profile


def build():
    if DEST.exists():
        raise ValueError('Preserve the existing v5 build; no implicit overwrite')
    if sha(OLD) != OLD_SHA:
        raise ValueError('Audited v4 ZIP changed')
    with ZipFile(OLD) as archive:
        for entry in archive.infolist():
            relative = Path(entry.filename).relative_to('sara_f1_submission_candidate')
            target = DEST / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(entry))
    for name in ['src/delivery_integrity.py', 'src/delivery_agent.py', 'data/active_agent.json',
                 'tests/test_delivery_profile.py']:
        path = DEST / name
        path.write_text(path.read_text().replace('submission_numeric_v4', 'submission_numeric_v5').replace('profile_v4.json', 'profile_v5.json'))
    old_profile = DEST / 'data/delivery/profile_v4.json'
    profile = json.loads(old_profile.read_text())
    profile['profile'] = 'submission_numeric_v5'
    profile['experimental_cache'] = dict(immutable_seed='data/experimental/jolpica',
        runtime_directory='data/experimental/runtime_cache/jolpica', runtime_integrity='snapshot content hash checked on read; mutable index excluded from delivery fingerprint')
    profile['audit_resources']['independent_review'] = 'results/independent_code_audit_v1/report.md'
    profile['audit_resources']['cache_fix'] = 'docs/cache_fix_v5.md'
    old_profile.unlink()
    write(DEST / PROFILE, profile)
    for name in ['src/delivery_feed.py', 'tests/test_delivery_cache.py', 'docs/cache_fix_v5.md']:
        target = DEST / name; target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    for source in (ROOT / 'results/independent_code_audit_v1').iterdir():
        if source.is_file():
            target = DEST / 'results/independent_code_audit_v1' / source.name
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(source.read_bytes())
    server = DEST / 'src/88_serve_delivery_agent.py'
    server.write_text(server.read_text().replace('from experimental_forecast import ExperimentalForecast',
        'from experimental_forecast import ExperimentalForecast\nfrom delivery_feed import DeliveryFeed').replace(
        'ExperimentalForecast(agent)))', 'ExperimentalForecast(agent, feed=DeliveryFeed())))'))
    javascript = DEST / 'web/delivery/app.js'
    javascript.write_text(javascript.read_text().replace('Verifying sources', 'Verifying numerical artifacts'))
    readme = DEST / 'README.md'
    readme.write_text(readme.read_text().replace('This submission candidate predicts', 'This v5 submission candidate predicts') + '''

## Cache safety and independent audit

The independent v4 audit found a delivery defect: refreshing the optional cache changed a pinned file and blocked historical replay. V5 preserves the immutable seed snapshots under `data/experimental/jolpica/` and initializes a separate writable store under `data/experimental/runtime_cache/jolpica/`. Only the latter is refreshed. Captured bodies are still checked against their recorded SHA-256 on read; capture-time and cutoff gates are unchanged. Cache hashes are integrity checks, not independent source certification. Runtime data are excluded from the delivery fingerprint and ZIP.

The numerical verifier writes (and on rerun replaces) `results/delivery_verification/numerical_check.json`, so this output directory must be writable. Saved scientific predictions and model files are separate and unchanged. See [cache fix and regression checks](docs/cache_fix_v5.md) and [the preserved independent audit](results/independent_code_audit_v1/report.md). Audit findings describe the previous v4 package; they are not silently rewritten. The experimental history gate checks round coverage and entrant structural plausibility, not an independently reconciled entrant roster.
''')
    ignore = DEST / '.gitignore'
    ignore.write_text(ignore.read_text() + 'data/experimental/runtime_cache/\nresults/delivery_verification/\n')
    refresh()
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / 'build_receipt.json', dict(base_zip_sha256=OLD_SHA, profile='submission_numeric_v5',
        original_zip_preserved=True, scientific_model_changed=False, scientific_results_changed=False))


def finalize():
    checks = json.loads((OUT / 'candidate_checks.json').read_text())
    if not checks['all_passed']:
        raise ValueError('Passing checks required')
    profile = json.loads((DEST / PROFILE).read_text())
    for file, digest in profile['files_sha256'].items():
        if sha(DEST / file) != digest:
            raise ValueError('Checked candidate changed: ' + file)
    # Keep the original v4 lineage as historical evidence and record every
    # deliberate overlay separately; never mislabel changed code as exact-copy.
    previous = {}
    with ZipFile(OLD) as archive:
        for entry in archive.infolist():
            name = str(Path(entry.filename).relative_to('sara_f1_submission_candidate'))
            previous[name] = hashlib.sha256(archive.read(entry)).hexdigest()
    changes = {name: dict(v4_sha256=previous.get(name), v5_sha256=digest)
               for name, digest in profile['files_sha256'].items() if previous.get(name) != digest}
    write(DEST / 'data/delivery/v5_overlay.json', dict(base_zip_sha256=OLD_SHA,
        base_lineage_is_historical=True, changed_or_added=changes,
        removed=['data/delivery/profile_v4.json'], scientific_artifacts_changed=False))
    for name in ['92_build_cache_safe_delivery.py', '93_check_cache_safe_delivery.py']:
        (DEST / 'research_code' / name).write_bytes((ROOT / 'src' / name).read_bytes())
    for name in ['candidate_checks.json', 'candidate_tests.txt', 'candidate_numerical_check.json']:
        target = DEST / 'results/delivery_release_v5' / name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes((OUT / name).read_bytes())
    for name in ['original_integrity.json', 'resolution.json']:
        target = DEST / 'results/delivery_release_v5' / name
        target.write_bytes((OUT / name).read_bytes())
    profile = refresh()
    archive_path = ROOT / 'dist/sara_f1_submission_v5.zip'
    if archive_path.exists():
        raise ValueError('Refusing to overwrite an existing ZIP')
    with ZipFile(archive_path, 'w', ZIP_DEFLATED) as archive:
        for file in sorted([*profile['files_sha256'], PROFILE]):
            archive.write(DEST / file, DEST.name + '/' + file)
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for file in [*profile['files_sha256'], PROFILE]:
            assert hashlib.sha256(archive.read(DEST.name + '/' + file)).hexdigest() == sha(DEST / file)
    write(OUT / 'zip_receipt.json', dict(zip_path=str(archive_path), sha256=sha(archive_path),
        bytes=archive_path.stat().st_size, files=len(profile['files_sha256']) + 1,
        reflection_complete=False, immutable_seed_included=True, runtime_cache_included=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--finalize', action='store_true')
    finalize() if parser.parse_args().finalize else build()
