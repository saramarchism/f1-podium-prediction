"""Check current document navigation, field coverage and unchanged scientific/runtime bytes."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer
from urllib.parse import unquote
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'dist/sara_f1_submission_v7'
OUT = ROOT / 'results/repository_layout_v7'
PYTHON = ROOT / 'dist/sara_f1_submission_candidate/.venv/bin/python'


def inspect(directory):
    current = [directory / name for name in ['README.md', 'ERROR_ANALYSIS.md', 'REFLECTION.md', 'support/AGENTS.md', 'support/research_plan.md',
        'support/data_dictionary.md', 'support/THIRD_PARTY_NOTICES.md', 'support/README.md', 'support/EXPERIMENTAL_DATA_NOTICE.md', 'support/research_code/README.md', 'support/docs/archive/README.md']]
    current += list((directory / 'support/docs').glob('*.md'))
    links = 0
    for p in current:
        assert p.is_file(), p
        text = p.read_text()
        for match in re.finditer(r'\[[^\]]+\]\(([^)]+)\)', text):
            target = match.group(1).strip('<>')
            if '://' in target or target.startswith('#'): continue
            resolved = (p.parent / unquote(target.split('#')[0])).resolve()
            assert resolved.is_relative_to(directory.resolve()), (p, target)
            assert resolved.exists(), (p, target)
            links += 1
        # Archive explanations and past-tense error narratives are permitted;
        # active guides must not tell readers completed work is still pending.
        for pattern in [r'remain[s]? pending', r'still needs', r'not yet complete', r'next modelling step',
                        r'reflection.*deferred', r'will be added last', r'## Remaining work']:
            assert not re.search(pattern, text, re.I), (p, pattern)
    dictionary = (directory / 'support/data_dictionary.md').read_text()
    columns = 0
    for path in [*(directory / 'data/raw').glob('*.csv'), *(directory / 'data/derived').glob('*.csv')]:
        with path.open(newline='') as f:
            for field in next(csv.reader(f)):
                assert f'`{field}`' in dictionary, (path, field)
                columns += 1
    profile = json.loads((directory / 'data/delivery/profile_v5.json').read_text())
    resources = profile['audit_resources']
    html = (directory / 'web/delivery/audit.html').read_text()
    ids = re.findall(r'/audit/file\?id=([A-Za-z_]+)', html)
    for key in ids:
        assert key in resources and (directory / resources[key]).is_file(), key
    unchanged = 0; archived = 0
    with ZipFile(ROOT / 'dist/sara_f1_submission_v6.zip') as previous:
        for entry in previous.infolist():
            name = entry.filename.split('/', 1)[1]
            # Every prior runtime source byte, saved output, frozen datum and
            # original autonomous/audit artifact stays exactly the same.
            if name.startswith(('src/', 'models/', 'data/raw/', 'data/derived/', 'data/freezes/',
                                'data/process_comparison/', 'data/experimental/jolpica/', 'results/')):
                assert (directory / name).read_bytes() == previous.read(entry), name
                unchanged += 1
            if name.startswith('docs/archive/v5/') and name.endswith('.md'):
                assert (directory / 'support/docs/archive/v5' / Path(name).name).read_bytes() == previous.read(entry), name
                archived += 1
    for name, digest in profile['files_sha256'].items():
        assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest, name
    mapping = json.loads((directory / 'support/layout_map.json').read_text())['path_mapping']
    assert all((directory / value).is_file() for value in mapping.values())
    assert 'Reserved placeholder' in (directory / 'REFLECTION.md').read_text()
    return dict(mapped_original_files_retained=len(mapping), reflection_is_placeholder=True, current_documents=len(current), relative_links_checked=links, raw_and_derived_header_occurrences_documented=columns,
        audit_page_resource_links=len(ids), immutable_runtime_scientific_and_result_files_compared=unchanged,
        old_documents_archived_byte_identically=archived, all_passed=True,
        reflection_created=False, runtime_profile=profile['profile'], documentation_edition=profile['documentation_edition'])


def http_probe(directory):
    # Separate interpreter, importing exclusively from the delivered copy.
    code = '''import sys, importlib.util, json, threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.request import urlopen
root=Path.cwd();sys.path.insert(0,str(root/'src'))
from delivery_agent import DeliveryAgent
from delivery_feed import DeliveryFeed
from experimental_forecast import ExperimentalForecast
s=importlib.util.spec_from_file_location('documentation_http',root/'src/88_serve_delivery_agent.py')
web=importlib.util.module_from_spec(s);s.loader.exec_module(web)
a=DeliveryAgent();server=ThreadingHTTPServer(('127.0.0.1',0),web.make_handler(a,ExperimentalForecast(a,feed=DeliveryFeed())))
t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
try:
 base=f'http://127.0.0.1:{server.server_port}'
 for key in a.delivery_profile['audit_resources']:
  with urlopen(base+'/audit/file?id='+key) as response:assert response.status==200 and response.read()
 with urlopen(base+'/audit') as response:
  page=response.read().decode();assert 'Repository edition v7' in page
 with urlopen(base+'/api/predict?race_id=1121') as response:
  result=json.load(response);assert len(result['top_three'])==3
 print(json.dumps(dict(all_passed=True,audit_resources=len(a.delivery_profile['audit_resources']),public_api_called=False)))
finally:
 server.shutdown();server.server_close();t.join()
'''
    return [str(PYTHON), '-s', '-B', '-c', code]


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--directory', type=Path, default=DEFAULT)
    args = parser.parse_args(); directory = args.directory.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    record = inspect(directory); json_path = OUT / 'documentation_check.json'
    json_path.write_text(json.dumps(record, indent=2) + '\n')
    env = dict(os.environ)
    for key in ['PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV']: env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    checks = []
    for name, command in [
        ('numerical', [str(PYTHON), '-s', '-B', 'src/90_verify_delivery.py']),
        ('tests', [str(PYTHON), '-s', '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v']),
        ('http_documents', http_probe(directory))]:
        run = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True, timeout=180)
        (OUT / (name + '.stdout.txt')).write_text(run.stdout); (OUT / (name + '.stderr.txt')).write_text(run.stderr)
        checks.append(dict(name=name, exit=run.returncode, passed=run.returncode == 0))
        print(json.dumps(checks[-1]), flush=True)
    result = dict(all_passed=all(check['passed'] for check in checks), documentation=record, checks=checks,
        environment_reused=True, new_installation_claimed=False, model_refitted=False, public_api_called=False)
    (OUT / 'checks.json').write_text(json.dumps(result, indent=2) + '\n')
    if not result['all_passed']: raise SystemExit(1)


if __name__ == '__main__': main()
