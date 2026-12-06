"""Version the delivery to expose the unchanged issued FIA-assisted record in its UI."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'dist/sara_f1_submission_v8'
BASE=ROOT/'dist/sara_f1_submission_v7.zip'
OUT=ROOT/'results/trial_interface_v8'
PROFILE='data/delivery/profile_v5.json'
OLD_SHA='918b5e923e0bf0d51c882cec73faf19313e9942e3ead2d6c135702a179e5140e'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def refresh():
    p=DEST/PROFILE;profile=json.loads(p.read_text())
    profile['files_sha256']={str(f.relative_to(DEST)):sha(f) for f in sorted(DEST.rglob('*')) if f.is_file() and f!=p
        and not {'.venv','__pycache__'}.intersection(f.parts)
        and not str(f.relative_to(DEST)).startswith(('data/experimental/runtime_cache/','results/delivery_verification/',
            'results/delivery_agent_runs/','results/experimental_forecasts/'))}
    write(p,profile);return profile


def build():
    if DEST.exists():raise ValueError('Refusing to overwrite an existing version')
    if sha(BASE)!=OLD_SHA:raise ValueError('Preserved v7 ZIP changed')
    with ZipFile(BASE) as z:
        for e in z.infolist():
            path=DEST/Path(e.filename).relative_to('sara_f1_submission_v7')
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(e))
    shutil.copytree(ROOT/'results/experimental_fia_abu_dhabi_2026/frozen_trial_v1',DEST/'support/prospective_trial')
    for name in ['stored_trial.py']:
        shutil.copyfile(ROOT/'src'/name,DEST/'src'/name)
    shutil.copyfile(ROOT/'tests/test_stored_trial.py',DEST/'tests/test_stored_trial.py')
    p=DEST/'src/88_serve_delivery_agent.py';s=p.read_text()
    s=s.replace('from delivery_feed import DeliveryFeed','from delivery_feed import DeliveryFeed\nfrom stored_trial import StoredTrial')
    s=s.replace('    parent = sections.make_handler(agent, lab)','    parent = sections.make_handler(agent, lab)\n    stored = StoredTrial(agent)')
    s=s.replace("'/app.js': ('app.js', 'application/javascript; charset=utf-8')", "'/app.js': ('app.js', 'application/javascript; charset=utf-8'),\n                      '/trial.js': ('trial.js', 'application/javascript; charset=utf-8')")
    s=s.replace("elif parsed.path == '/api/audit':", "elif parsed.path == '/api/experimental/saved-trial':\n                    self.reply(200, stored.response())\n                elif parsed.path == '/api/experimental/verify-trial':\n                    self.reply(405, dict(error='Use the explicit verification button (POST).'))\n                elif parsed.path == '/api/audit':")
    s=s.replace('    return Handler', '''        def do_POST(self):
            if urlsplit(self.path).path != '/api/experimental/verify-trial':
                return super().do_POST()
            try:
                self.reply(200, stored.verify_calculation())
            except ValueError as exc:
                self.reply(422, dict(error=str(exc)))
            except OSError:
                self.reply(503, dict(error='Recorded trial is unavailable. Verify the package.'))
    return Handler''')
    p.write_text(s)
    p=DEST/'web/delivery/experimental.html';s=p.read_text()
    s=s.replace('<script src="/lab.js" defer></script>','<script src="/lab.js" defer></script><script src="/trial.js" defer></script>')
    s=s.replace('A forecast for the next race.','Experimental forecasts.')
    s=s.replace('A separate trial using the fixed project model with recently acquired public data.','The issued FIA-assisted trial and a separate live API workflow, using the fixed project model.')
    s=s.replace('New data come from the public Jolpica API. They have not received the source/version audit applied to the main project. This section does not alter its dataset, model or test results.',
        'The saved trial uses reviewed FIA qualifying and experimental API history. The live workflow below uses API inputs. Historical extensions have not received the full source/version audit of the main project. Its dataset, model and test results are unchanged.')
    anchor='<section class="panel"><form id="lab-form">'
    panel='''<section class="panel" aria-labelledby="saved-trial-title"><div class="eyebrow">SAVED FIA-ASSISTED TRIAL</div>
<h2 id="saved-trial-title">Abu Dhabi 2026 · Original prospective forecast</h2>
<p>Qualifying comes from the reviewed FIA final classification. Current-season history comes from the separately checked API extension. This recorded forecast was issued before the race; opening it does not generate a new prediction.</p>
<p id="saved-timing" class="hint">Loading the original record…</p>
<button type="button" id="open-saved" disabled>Open saved FIA forecast</button>
<button type="button" id="verify-saved" disabled>Verify saved calculation</button>
<p id="saved-status" role="status" aria-live="polite"></p>
<div id="saved-prediction" hidden><p>Three predicted podium members, without a finishing order. Model estimates are experimental.</p><div id="saved-cards" class="cards"></div><p id="saved-record" class="hint"></p><ul id="saved-warnings"></ul></div>
<p>The original source documents are not bundled. Numerical/API replay is available offline and does not rerun the native-document audit.</p>
<p><a href="/audit/file?id=prospective_trial">Trial report, sources and limitations</a></p></section>
<details class="panel"><summary>Try the separate live API workflow</summary><p>The controls below require API qualifying data. They do not import FIA documents automatically. Use the saved trial above for the issued FIA-assisted Abu Dhabi record.</p>
'''
    if anchor not in s:raise ValueError('Experimental form anchor missing')
    s=s.replace(anchor,panel+anchor)
    s=s.replace('<details class="panel"><summary>Which data are used?</summary>','</details><details class="panel"><summary>Which data are used by the live API workflow?</summary>')
    p.write_text(s)
    shutil.copyfile(ROOT/'web/trial.js',DEST/'web/delivery/trial.js')
    p=DEST/'web/delivery/audit.html';s=p.read_text().replace('Repository edition v7','Repository edition v8')
    s=s.replace('</ul></section>','<li><a href="/audit/file?id=prospective_trial">Issued FIA-assisted Abu Dhabi 2026 trial</a></li></ul></section>');p.write_text(s)
    p=DEST/'README.md';s=p.read_text()
    start=s.index('## Four submission components')
    s=s[:start]+'''## FIA-assisted Abu Dhabi trial

Open `/experimental` and select **Open saved FIA forecast** in the top panel. This displays the original forecast issued on 6 December at 09:37 Italy, with Saturday's information cutoff. **Verify saved calculation** reconstructs all 330 feature values and 22 model probabilities/picks from the captured numerical/API inputs, without network access, fitting or issuing a new forecast. Original probabilities, selections and timestamps remain unchanged.

The collapsible **live API workflow** is separate and still requires API qualifying. FIA documents are not automatically imported through that workflow. See [the trial report](support/prospective_trial/README.md). This single experiment does not validate 2026 accuracy or change the historical test.

'''+s[start:]
    s=s.replace('Repository edition v7','Repository edition v8')
    p.write_text(s)
    p=DEST/'support/README.md';s=p.read_text();s+='\n## Issued prospective example\n\n[Abu Dhabi 2026 trial](prospective_trial/README.md): immutable original forecast, source metadata, captured API bodies and numerical qualifying inputs. Open it from the experimental page; offline computational verification is distinct from a new forecast or a native-document audit.\n';p.write_text(s)
    p=DEST/PROFILE;profile=json.loads(p.read_text());profile['documentation_edition']='trial_interface_v8'
    profile['audit_resources']['prospective_trial']='support/prospective_trial/README.md';write(p,profile)
    shutil.copyfile(Path(__file__),DEST/'support/research_code/103_add_trial_interface.py')
    refresh();OUT.mkdir(parents=True,exist_ok=True)
    write(OUT/'build_receipt.json',dict(base_zip_sha256=OLD_SHA,original_forecast_unchanged=True,model_changed=False,
        scientific_test_changed=False,reflection_changed=False))


def finalize():
    checks=json.loads((OUT/'checks.json').read_text())
    if not checks['all_passed']:raise ValueError('Passing checks required')
    profile=json.loads((DEST/PROFILE).read_text())
    for name,digest in profile['files_sha256'].items():
        if sha(DEST/name)!=digest:raise ValueError('Checked file changed: '+name)
    for name in ['checks.json','tests.stderr.txt','numerical.stdout.txt']:
        p=DEST/'results/trial_interface_v8'/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(OUT/name,p)
    profile=refresh();archive=ROOT/'dist/sara_f1_submission_v8.zip'
    if archive.exists():raise ValueError('Refusing to overwrite ZIP')
    with ZipFile(archive,'w',ZIP_DEFLATED) as z:
        for name in sorted([*profile['files_sha256'],PROFILE]):z.write(DEST/name,DEST.name+'/'+name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for name in [*profile['files_sha256'],PROFILE]:assert hashlib.sha256(z.read(DEST.name+'/'+name)).hexdigest()==sha(DEST/name)
    write(OUT/'zip_receipt.json',dict(zip_path=str(archive),sha256=sha(archive),bytes=archive.stat().st_size,
        files=len(profile['files_sha256'])+1,reflection_is_placeholder=True,model_and_main_results_changed=False))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--finalize',action='store_true')
    finalize() if p.parse_args().finalize else build()
