"""Check the separately installed delivery candidate without accessing original PDFs."""
import json
import argparse
import os
import socket
import subprocess
import time
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'dist/sara_f1_submission_v5'
OUT = ROOT / 'results/delivery_release_v5'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume-failed', action='store_true')
    args = parser.parse_args()
    env = dict(os.environ)
    for key in ['PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV']:
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
    interpreter = str(ROOT / 'dist/sara_f1_submission_candidate/.venv/bin/python')
    previous = json.loads((OUT / 'candidate_checks.json').read_text()) if args.resume_failed else None
    checks = [check for check in previous['checks'] if check['passed']] if previous else []
    commands = [('pip_check', ['-I', '-m', 'pip', '--isolated', 'check'], 0),
        ('numerical', ['-s', '-B', 'src/90_verify_delivery.py'], 0),
        ('tests', ['-s', '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], 0),
        ('list', ['-s', '-B', 'src/87_run_delivery_agent.py', '--list'], 0),
        ('reject_training', ['-s', '-B', 'src/87_run_delivery_agent.py', '--race-id', '1011'], 2)]
    for name, args, expected in commands:
        if previous and any(check['name'] == name and check['passed'] for check in previous['checks']):
            continue
        run = subprocess.run([interpreter, *args], cwd=DEST, env=env, capture_output=True, text=True, timeout=180)
        (OUT / ('candidate_' + name + '.stdout.txt')).write_text(run.stdout)
        (OUT / ('candidate_' + name + '.stderr.txt')).write_text(run.stderr)
        checks.append(dict(name=name, expected_exit=expected, observed_exit=run.returncode, passed=run.returncode == expected))
        print(json.dumps(checks[-1]), flush=True)
    (OUT / 'candidate_tests.txt').write_text((OUT / 'candidate_tests.stderr.txt').read_text())
    numerical = DEST / 'results/delivery_verification/numerical_check.json'
    if numerical.exists():
        (OUT / 'candidate_numerical_check.json').write_bytes(numerical.read_bytes())
    if not all(c['passed'] for c in checks):
        (OUT / 'candidate_checks.json').write_text(json.dumps(dict(all_passed=False, checks=checks), indent=2) + '\n')
        raise SystemExit(1)
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1', 0)); port = reserve.getsockname()[1]
    command = [interpreter, '-s', '-B', str(DEST / 'src/88_serve_delivery_agent.py'), '--port', str(port)]
    server = subprocess.Popen(command, cwd=DEST.parent, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    requests = []
    try:
        base = f'http://127.0.0.1:{port}'
        for _ in range(100):
            try:
                with urlopen(base + '/', timeout=0.2) as response: response.read()
                break
            except (URLError, TimeoutError): time.sleep(0.1)
        else: raise RuntimeError('Delivery server did not start')
        for path, phrase in [('/', 'not reproduced here'), ('/experimental', 'not reproduced here'), ('/audit', 'general redistribution permission')]:
            with urlopen(base + path, timeout=5) as response:
                assert phrase in response.read().decode(), path
            requests.append(dict(path=path, passed=True))
        with urlopen(base + '/api/audit') as response: assert json.load(response)['calendar_gp'] == 152
        for key in json.loads((DEST / 'data/delivery/profile_v5.json').read_text())['audit_resources']:
            with urlopen(base + '/audit/file?id=' + key, timeout=5) as response: assert len(response.read()) > 0
            requests.append(dict(path='/audit/file?id=' + key, passed=True))
        with urlopen(base + '/api/predict?race_id=1121', timeout=10) as response:
            value = json.load(response)
            assert value['agent_version'] == 'submission_numeric_v5'
            assert value['verification']['native_documents_rechecked_this_run'] is False
        requests.append(dict(path='/api/predict?race_id=1121', passed=True))
        for path in ['/data/official/private.pdf', '/audit/file?id=../../README.md']:
            try: urlopen(base + path); raise AssertionError('Expected rejection')
            except HTTPError as error: assert error.code == 404
            requests.append(dict(path=path, passed=True))
    finally:
        server.terminate(); stdout, stderr = server.communicate(timeout=10)
        (OUT / 'candidate_server.stdout.txt').write_text(stdout)
        (OUT / 'candidate_server.stderr.txt').write_text(stderr)
    result = dict(all_passed=True, checks=checks, http_checks=requests, server_command=command,
        resumed_after_documented_test_scope_fix=previous is not None,
        alternate_working_directory=True, native_documents_present=False, public_api_called=False,
        scientific_model_fitted=False, original_source_archive_used_by_runtime=False,
        browser_visual_check=False, server_stopped=True)
    (OUT / 'candidate_checks.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
