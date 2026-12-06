"""Reorganize the checked delivery for four-component review; preserve scientific bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote
from zipfile import ZipFile, ZIP_DEFLATED
import os

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'dist/sara_f1_submission_v6.zip'
BASE_SHA = '75e7966e87ce298f66727a135072c14859f5f671cb99ef7657a9bb9807d693c3'
DEST = ROOT / 'dist/sara_f1_submission_v7'
OUT = ROOT / 'results/repository_layout_v7'
PROFILE = 'data/delivery/profile_v5.json'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def refresh():
    path = DEST / PROFILE; profile = json.loads(path.read_text())
    profile['files_sha256'] = {str(p.relative_to(DEST)): sha(p) for p in sorted(DEST.rglob('*'))
        if p.is_file() and p != path and not {'.venv', '__pycache__'}.intersection(p.parts)
        and not str(p.relative_to(DEST)).startswith(('data/experimental/runtime_cache/', 'results/delivery_verification/',
            'results/delivery_agent_runs/', 'results/experimental_forecasts/'))}
    write_json(path, profile)
    return profile


def build():
    if DEST.exists(): raise ValueError('Preserve existing builds; no implicit overwrite')
    if sha(BASE) != BASE_SHA: raise ValueError('Checked v6 ZIP changed')
    with ZipFile(BASE) as z:
        content = {entry.filename.split('/', 1)[1]: z.read(entry) for entry in z.infolist()}
    mapping = {}
    for name in content:
        if name == 'docs/error_analysis.md': new = 'ERROR_ANALYSIS.md'
        elif name.startswith('docs/'): new = 'support/' + name
        elif name.startswith('research_code/'): new = 'support/' + name
        elif name.startswith('LICENSES/'): new = 'support/' + name
        else: new = {'AGENTS.md': 'support/AGENTS.md', 'plan.md': 'support/research_plan.md',
            'data/README.md': 'support/data_dictionary.md',
            'THIRD_PARTY_NOTICES.md': 'support/THIRD_PARTY_NOTICES.md',
            'data/experimental/NOTICE.md': 'support/EXPERIMENTAL_DATA_NOTICE.md'}.get(name, name)
        mapping[name] = new
    for old, body in content.items():
        target = DEST / mapping[old]; target.parent.mkdir(parents=True, exist_ok=True)
        # Rewrite active human-document links, never frozen reports, original
        # source-code bytes, historical document bytes or the autonomous snapshot.
        active = (old in ['README.md', 'AGENTS.md', 'plan.md', 'data/README.md', 'THIRD_PARTY_NOTICES.md', 'docs/archive/README.md',
                          'data/experimental/NOTICE.md', 'research_code/README.md'] or
                  old.startswith('docs/') and '/archive/' not in old)
        if active and old.endswith('.md'):
            text = body.decode()
            def link(match):
                value = match.group(2).strip('<>')
                if '://' in value or value.startswith('#'): return match[0]
                filename, sep, fragment = value.partition('#')
                previous = Path(os.path.normpath(str(Path(old).parent / unquote(filename)))).as_posix()
                renamed = mapping.get(previous)
                if renamed is None:
                    # Directory links also follow the moved documentation/code.
                    renamed = 'support/' + previous if previous in ['docs', 'research_code', 'LICENSES'] else previous
                relative = os.path.relpath(DEST / renamed, target.parent)
                return '[' + match.group(1) + '](' + relative + (sep + fragment if sep else '') + ')'
            text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, text)
            def inline(match):
                value = match.group(1)
                if value in mapping: value = mapping[value]
                elif value == 'research_code/': value = 'support/research_code/'
                elif value == 'docs/': value = 'support/docs/'
                return '`' + value + '`'
            text = re.sub(r'`([^`\n]+)`', inline, text)
            text = text.replace('documentation edition v6', 'repository edition v7').replace('documentation-only v6 edition', 'layout-only v7 edition')
            target.write_text(text)
        else: target.write_bytes(body)
    # Main README preserves design/results/setup but leads with the four required
    # components and a short route to optional supporting evidence.
    readme = DEST / 'README.md'; text = readme.read_text()
    position = text.index('## Run the agent')
    text = text[:position] + '''## Four submission components

| Component | Location |
|---|---|
| README | This page: question, method, results and execution instructions |
| Code | [src/](src/), with runtime assets, data and saved models in the folders below |
| Error analysis | [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md) |
| One-page personal reflection | [REFLECTION.md](REFLECTION.md), an explicitly marked placeholder reserved for Sara's account |

Additional methodological guides, checks, source notices and historical documentation are collected in [support/](support/README.md). They are supporting evidence within this same repository, not separate submissions.

''' + text[position:]
    position = text.index('## Repository structure')
    text = text[:position] + '''## Repository structure

```text
README.md                  Project overview and run instructions
src/                       Agent code and portable entry points
ERROR_ANALYSIS.md          Main error-analysis document
REFLECTION.md              Reserved placeholder for Sara's one-page reflection
support/                   Additional documentation and inspection code
  README.md                Index of supporting material
  research_plan.md         Research question, hypothesis and design
  data_dictionary.md       Fields, units, keys and missingness
  AGENTS.md                Consolidated project instructions
  docs/                    Verification, comparison, case study and history
  research_code/           Preserved original analysis/audit code for inspection
data/                      Unchanged inputs, numerical snapshots and manifests
models/                    Exact saved estimators
results/                   Unchanged study outputs and subsequent check records
tests/                     Runtime and integrity checks
web/                       Interface assets
requirements.txt           Pinned dependencies
```

Data, models, results and interface assets stay at their working paths because the runtime uses them. Original numerical reports and the autonomous snapshot retain their original bytes and layout as evidence. Current explanatory documents are grouped under `support/`; its index distinguishes preserved records from current instructions.

Repository edition v7 preserves the `submission_numeric_v5` runtime and the same scientific model/results. The one-page personal reflection is deliberately not drafted by this reorganization. [Supporting documentation](support/README.md) provides the detailed verification and source scope.
'''
    readme.write_text(text)
    (DEST / 'REFLECTION.md').write_text('# Personal reflection\n\n**Reserved placeholder.** Sara\'s one-page personal reflection has not been drafted. This file contains no reflection or attributed personal experience.\n')
    (DEST / 'support/README.md').write_text(SUPPORT)
    notice = DEST / 'support/EXPERIMENTAL_DATA_NOTICE.md'
    notice.write_text(notice.read_text().replace('in `jolpica/`', 'in `data/experimental/jolpica/`'))
    inspection = DEST / 'support/research_code/README.md'
    inspection.write_text(inspection.read_text() + '\nThese inspection copies retain original bytes and original research-layout assumptions. Their relocation does not make them portable execution commands. Use the root README and unchanged `src/` entry points for the delivered agent.\n')
    profile_path = DEST / PROFILE; profile = json.loads(profile_path.read_text())
    profile['audit_resources'] = {key: mapping.get(value, value) for key, value in profile['audit_resources'].items()}
    profile['audit_resources']['support'] = 'support/README.md'
    profile['documentation_edition'] = 'repository_layout_v7'
    write_json(profile_path, profile)
    html = DEST / 'web/delivery/audit.html'
    text = html.read_text().replace('Documentation edition v6', 'Repository edition v7')
    text = text.replace('</ul></section>', '<li><a href="/audit/file?id=support">Supporting documentation index</a></li></ul></section>')
    html.write_text(text)
    write_json(DEST / 'support/layout_map.json', dict(base_zip_sha256=BASE_SHA, path_mapping=mapping,
        runtime_profile_unchanged='submission_numeric_v5', numerical_artifacts_changed=False,
        reflection_is_placeholder=True))
    (DEST / 'support/research_code/96_organize_submission_repository.py').write_bytes(Path(__file__).read_bytes())
    refresh()
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / 'build_receipt.json', dict(base_zip_sha256=BASE_SHA, model_changed=False,
        results_changed=False, reflection_written=False, reflection_placeholder=True))


def finalize():
    checks = json.loads((OUT / 'checks.json').read_text())
    if not checks['all_passed']: raise ValueError('Passing layout/runtime checks required')
    profile = json.loads((DEST / PROFILE).read_text())
    for name, digest in profile['files_sha256'].items():
        if sha(DEST / name) != digest: raise ValueError('Checked file changed: ' + name)
    for name in ['checks.json', 'documentation_check.json', 'tests.stderr.txt', 'numerical.stdout.txt']:
        target = DEST / 'results/repository_layout_v7' / name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes((OUT / name).read_bytes())
    profile = refresh()
    archive = ROOT / 'dist/sara_f1_submission_v7.zip'
    if archive.exists(): raise ValueError('Refusing to overwrite an existing ZIP')
    with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
        for name in sorted([*profile['files_sha256'], PROFILE]): z.write(DEST / name, DEST.name + '/' + name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for name in [*profile['files_sha256'], PROFILE]:
            assert hashlib.sha256(z.read(DEST.name + '/' + name)).hexdigest() == sha(DEST / name)
    write_json(OUT / 'zip_receipt.json', dict(zip_path=str(archive), sha256=sha(archive), bytes=archive.stat().st_size,
        files=len(profile['files_sha256']) + 1, reflection_is_placeholder=True, model_and_results_changed=False))


SUPPORT = '''# Supporting documentation

The four main components are visible at the repository root: [README](../README.md), [code](../src/), [error analysis](../ERROR_ANALYSIS.md) and [reflection placeholder](../REFLECTION.md). This folder collects optional depth and evidence; it is included in the same repository and ZIP.

## Method and data

- [Research plan](research_plan.md): question, hypothesis, chronological splits and interpretation.
- [Data dictionary](data_dictionary.md): every raw/derived CSV field, units, keys, missingness and historical JSON semantics.
- [Consolidated agent instructions](AGENTS.md): scientific and engineering safeguards; an English handoff summary rather than a fabricated original transcript.
- [Model and momentum](docs/model_and_momentum.md): lagged driver/team statistics, preprocessing and fixed-model selection.

## Checks, comparison and interpretation

- [Verification map](docs/verification.md): what was checked, how, against what and the limits of each check.
- [Sara's actual checks](docs/manual_checks_sara.md) and [spreadsheet method](docs/manual_metric_check_guide.md).
- [Guided/autonomous comparison](docs/guided_autonomous_comparison.md): actual separate run, decisions and common-race results; not a controlled causal experiment.
- [Independent audit](../results/independent_code_audit_v1/report.md), [original findings](../results/independent_code_audit_v1/findings.json) and [cache correction](docs/cache_fix_v5.md).
- [Clean execution](docs/clean_execution.md), including the distinction between fresh installation and later reuse of the isolated environment.
- [São Paulo 2024 case](docs/sao_paulo_2024_case_study.md): shared failure and pre-cutoff information versus hindsight.

## Sources and evidence

- [Verification scope](docs/delivery_verification_scope.md): native publications consulted during development and omitted from distribution; numerical checks do not rerun their audit.
- [Inclusion decisions](docs/redistribution_review.md), [third-party notices](THIRD_PARTY_NOTICES.md), [experimental data notice](EXPERIMENTAL_DATA_NOTICE.md) and [publisher CC0 dedication](LICENSES/RaceData-CC0-1.0.txt).
- [152-GP decision ledger](../data/delivery/race_decisions.csv), [original artifact catalogue](../data/delivery/original_artifact_catalogue.csv) and [original lineage](../data/delivery/lineage.json).
- [Development error record](docs/development_error_log.md) and [historical documents](docs/archive/README.md). Creation-time states and original paths remain historical, not current instructions.
- [Original research code](research_code/README.md) for inspection; some scripts require original dependencies, layout and the omitted source archive. Portable entry points remain under root `src/`.

Original numerical study reports, independent audit outputs and the autonomous snapshot remain in `results/` and `data/` with their original bytes and working paths. They are evidence artifacts, not additional standalone deliverables. [Layout mapping](layout_map.json) records every moved file. No model, source decision, feature or stored prediction changed. The reflection file is an explicit placeholder, not a completed personal account.
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--finalize', action='store_true')
    finalize() if parser.parse_args().finalize else build()
