"""Create a documentation-only delivery edition from the unchanged checked v5 ZIP."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'dist/sara_f1_submission_v5.zip'
DEST = ROOT / 'dist/sara_f1_submission_v6'
OUT = ROOT / 'results/submission_documents_v6'
PROFILE = 'data/delivery/profile_v5.json'  # Runtime remains the tested v5 implementation.
BASE_SHA = '89acc276f09d10be3c34646dc26da3c3f88c75b0d4d79d69c0363fffe8c59b00'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, text):
    p = DEST / name; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.strip() + '\n')


def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def refresh():
    p = DEST / PROFILE; profile = json.loads(p.read_text())
    profile['files_sha256'] = {str(f.relative_to(DEST)): sha(f) for f in sorted(DEST.rglob('*'))
        if f.is_file() and f != p and not {'.venv', '__pycache__'}.intersection(f.parts)
        and not str(f.relative_to(DEST)).startswith(('data/experimental/runtime_cache/', 'results/delivery_verification/',
            'results/delivery_agent_runs/', 'results/experimental_forecasts/'))}
    json_write(p, profile)
    return profile


def build():
    if DEST.exists(): raise ValueError('Preserve existing builds; do not overwrite implicitly')
    if sha(BASE) != BASE_SHA: raise ValueError('Checked v5 ZIP changed')
    with ZipFile(BASE) as z:
        for entry in z.infolist():
            rel = Path(entry.filename).relative_to('sara_f1_submission_v5')
            target = DEST / rel; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(entry))
    # Original document bytes remain available as a labelled historical archive.
    for p in list((DEST / 'docs').glob('*.md')):
        target = DEST / 'docs/archive/v5' / p.name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(p.read_bytes())
    write('docs/archive/README.md', '''# Historical documentation

`v5/` preserves the previous delivery's document bytes. These are development and earlier release records, not current setup instructions or a list of unfinished work. Their dates, earlier status statements, original file references and limitations are retained as historical evidence. Some relative links refer to the layout at the time and are not portable navigation. Read the current [project README](../../README.md), [verification guide](../verification.md) and [error analysis](../error_analysis.md) for the documented final technical state.

Original numerical outputs, manifests, independent-audit findings and the autonomous-run snapshot elsewhere in the repository also retain their original bytes. Creation-time pending fields are historical, not requests to repeat completed work. Their subsequent checks are recorded in the verification guide. No retrospective rewrite is presented as an original run.
''')
    # Old release narrative is available only in the clearly labelled archive.
    (DEST / 'docs/delivery_release_v4.md').unlink()
    write('README.md', README)
    write('AGENTS.md', INSTRUCTIONS)
    write('plan.md', PLAN)
    write('docs/model_and_momentum.md', MODEL)
    write('docs/clean_execution.md', CLEAN)
    write('docs/verification.md', VERIFICATION)
    write('docs/redistribution_review.md', RIGHTS)
    write('docs/development_error_log.md', DEVELOPMENT)
    write('docs/delivery_verification_scope.md', SCOPE)
    write('docs/cache_fix_v5.md', CACHE)
    manual = (DEST / 'docs/manual_checks_sara.md').read_text()
    manual = manual.replace(' The reflection remains deferred and must reflect Sara’s own experience.', '')
    write('docs/manual_checks_sara.md', manual)
    error = (DEST / 'docs/error_analysis.md').read_text()
    error = error.replace('; its earlier pending-work statements describe past stages', '')
    error = error.replace(" It is not Sara's personal reflection, which remains deferred.", '')
    error = error.replace('that retrospective comparison is distinct from a full fresh-session audit of the guided code or a clean-installation check.',
        'that retrospective comparison is documented separately from the completed independent audit and clean-execution checks in the [verification guide](verification.md).')
    error = error.replace('script80 (original local artifact not bundled; see the audit catalogue)',
        '[script80](../research_code/80_describe_fixed_test_errors.py)')
    error = error.replace('The final package still needs an inclusion/language review.',
        'The submission uses the separate English interface and current English guides; original evidence and numerical results retain their original bytes.')
    error = error.replace("The user's interventions on scope, efficiency and the bounded improvement step are part of the guided workflow, not evidence that an autonomous comparison has already succeeded.",
        "Sara's interventions on scope, efficiency and the bounded improvement step are documented as part of the guided workflow; the separate autonomous comparison has its own retained inputs and results.")
    error = error.replace('## Reproduction and remaining work', '## Reproduction and subsequent verification')
    start = error.index('Run `.venv/bin/python src/80_describe_fixed_test_errors.py`')
    error = error[:start] + '''The delivered numerical check is `.venv/bin/python src/90_verify_delivery.py`. The original error-description generator is retained under `research_code/` for inspection; it requires original development dependencies and is not the portable runtime entry point. The [generated summary](../results/final_error_analysis_v1/summary.json) and receipt preserve the descriptive calculation without changing predictions.

The original evaluation report's creation-time human-check flag remains unchanged. [Sara's later check](manual_checks_sara.md) records the completed spreadsheet work. The [autonomous comparison](guided_autonomous_comparison.md), [independent audit](../results/independent_code_audit_v1/report.md), [cache correction](cache_fix_v5.md) and [verification guide](verification.md) document subsequent checks and their limits.

### Independent audit finding D01: mutable cache pinned as immutable

The separate audit reproduced an operational failure in the earlier v4 delivery: a successful refresh rewrote the experimental index and blocked historical replay, audit access and a fresh startup. The saved scientific files were unaffected. V5 corrected the defect by retaining a protected seed and using a separate writable runtime store. Mocked HTTP refresh, subsequent replay/audit access, fresh-interpreter replay, snapshot corruption rejection and all 958 frozen probability comparisons pass in the 39-test suite. Original audit findings are preserved rather than rewritten. The documentary v6 edition retains that same runtime implementation.

The audit also identified a weaker dated-report publication bound for Britain 2021 and a structural, rather than independently reconciled, experimental entrant-roster gate. These remain disclosed limitations; the cache fix does not resolve them or change source admission. No exhaustive new native-source audit or prospective accuracy claim is made.
'''
    write('docs/error_analysis.md', error)
    # Correct navigational references to code actually delivered for inspection.
    for name in ['guided_autonomous_comparison.md', 'sao_paulo_2024_case_study.md']:
        p = DEST / 'docs' / name
        s = p.read_text().replace('../src/81_compare_guided_autonomous.py', '../research_code/81_compare_guided_autonomous.py')
        s = s.replace('../src/80_describe_fixed_test_errors.py', '../research_code/80_describe_fixed_test_errors.py')
        write('docs/' + name, s)
    notice = (DEST / 'THIRD_PARTY_NOTICES.md').read_text().replace(
        'explains the remaining archive/reproducibility issue. No public repository or final ZIP has been published by this review.',
        'explains the selected document-free distribution and its numerical verification scope. Source bodies remain outside this package; source references and original fingerprints are retained.')
    write('THIRD_PARTY_NOTICES.md', notice)
    make_dictionary()
    finish_documents()
    # Distinguish the document edition from the unchanged runtime/model versions.
    p = DEST / PROFILE; profile = json.loads(p.read_text())
    profile['documentation_edition'] = 'submission_documents_v6'
    profile['audit_resources'].update(verification='docs/verification.md', data_dictionary='data/README.md',
        research_plan='plan.md', instructions='AGENTS.md')
    json_write(p, profile)
    (DEST / 'research_code/94_prepare_submission_documents.py').write_bytes(Path(__file__).read_bytes())
    refresh()
    OUT.mkdir(parents=True, exist_ok=True)
    json_write(OUT / 'build_receipt.json', dict(base_zip_sha256=BASE_SHA, runtime_profile_unchanged='submission_numeric_v5',
        document_edition='submission_documents_v6', model_refitted=False, reflection_written=False))


def finish_documents():
    p = DEST / 'docs/sao_paulo_2024_case_study.md'
    s = p.read_text()
    s = s.replace("The notes below can inform Sara's eventual reflection, but are not a first-person reflection or an account of feelings/learning she has not expressed. ", '')
    if '## Reflection discussion points, deferred' in s:
        s = s.split('## Reflection discussion points, deferred')[0]
    write(str(p.relative_to(DEST)), s)
    p = DEST / 'docs/guided_autonomous_comparison.md'
    s = p.read_text().replace(" Sara's eventual reflection can use these actual findings in her own account; it has not been written here.", '')
    start = s.find('Keep the preserved autonomous run and this review')
    if start >= 0:
        s = s[:start] + '''The original autonomous run remains unchanged as process evidence, with separate source and data notices. Neither consumed test is available for further model selection. The standalone partial analysis is not a second independently validated production agent.

The portable numerical checker is `src/90_verify_delivery.py`; it includes the preserved common-race membership comparison. The original comparison generator is available at [research_code/81_compare_guided_autonomous.py](../research_code/81_compare_guided_autonomous.py) for inspection and needs its original development dependencies. It is not the portable startup command. Current [verification](verification.md) and [inclusion decisions](redistribution_review.md) distinguish those scopes.
'''
    write(str(p.relative_to(DEST)), s)
    # Treat HTML evidence labels as documentation; all executable runtime bytes
    # remain unchanged. Expose the added guides through the existing allowlist.
    p = DEST / 'web/delivery/audit.html'
    s = p.read_text().replace('Submission numerical profile v4', 'Documentation edition v6 · Numerical runtime profile v5')
    s = s.replace('separate autonomous analysis and numerical review.', 'separate autonomous analysis, fresh-session audit and numerical review.')
    links = ''.join(f'<li><a href="/audit/file?id={key}">{label}</a></li>' for key, label in [
        ('verification', 'Verification map'), ('research_plan', 'Research plan'),
        ('data_dictionary', 'Data dictionary and units'), ('instructions', 'Consolidated agent instructions'),
        ('independent_review', 'Original independent audit'), ('cache_fix', 'Cache correction and regression checks')])
    if '/audit/file?id=verification' not in s:
        s = s.replace('</ul></section>', links + '</ul></section>')
    p.write_text(s)
    # Presentation spacing only; never apply to frozen reports or the archive.
    for p in [DEST / 'README.md', DEST / 'AGENTS.md', DEST / 'plan.md', DEST / 'data/README.md', *(DEST / 'docs').glob('*.md')]:
        s = p.read_text()
        s = re.sub(r'\b(The|the|all|All|with|across|contains|recorded|retains|retained|rebuilds|recalculates|only|is|of|versus|identifies|and|seed|Python|Britain|December|November|consumed|script)(?=\d)', r'\1 ', s)
        # These replacements cannot affect an identifier/path, hash or URL.
        s = s.replace('model identifies101', 'model identifies 101').replace('with15/', 'with 15/').replace('versus12/', 'versus 12/')
        p.write_text(s)


def finalize():
    checks = json.loads((OUT / 'checks.json').read_text())
    if not checks['all_passed']: raise ValueError('Passing checks required')
    p = DEST / PROFILE; old = json.loads(p.read_text())
    for name, digest in old['files_sha256'].items():
        if sha(DEST / name) != digest: raise ValueError('Checked file changed: ' + name)
    with ZipFile(BASE) as z:
        previous = {entry.filename.split('/', 1)[1]: hashlib.sha256(z.read(entry)).hexdigest() for entry in z.infolist()}
    overlay = {name: dict(v5_sha256=previous.get(name), v6_sha256=digest)
               for name, digest in old['files_sha256'].items() if previous.get(name) != digest}
    json_write(DEST / 'data/delivery/documentation_v6_overlay.json', dict(base_zip_sha256=BASE_SHA,
        document_revision_only=True, unchanged_runtime_profile='submission_numeric_v5',
        changed_or_added=overlay, removed=['docs/delivery_release_v4.md'],
        scientific_data_models_and_results_unchanged=True, reflection_created=False))
    for name in ['checks.json', 'documentation_check.json', 'tests.stderr.txt', 'numerical.stdout.txt']:
        target = DEST / 'results/submission_documents_v6' / name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes((OUT / name).read_bytes())
    profile = refresh(); archive = ROOT / 'dist/sara_f1_submission_v6.zip'
    if archive.exists(): raise ValueError('Refusing to overwrite an existing ZIP')
    with ZipFile(archive, 'w', ZIP_DEFLATED) as z:
        for name in sorted([*profile['files_sha256'], PROFILE]): z.write(DEST / name, DEST.name + '/' + name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for name in [*profile['files_sha256'], PROFILE]:
            assert hashlib.sha256(z.read(DEST.name + '/' + name)).hexdigest() == sha(DEST / name)
    json_write(OUT / 'zip_receipt.json', dict(zip_path=str(archive), sha256=sha(archive), bytes=archive.stat().st_size,
        files=len(profile['files_sha256']) + 1, reflection_included=False, model_and_results_changed=False))


README = '''# F1 podium prediction after qualifying

Sara's individual AI project uses qualifying position, recent driver form and current-season team momentum to predict **Grand Prix podium membership**, rather than exact finishing order. Codex assisted with analysis and implementation; Sara guided methodological decisions and performed the source and spreadsheet checks documented below. The delivered agent is a deterministic Python workflow using saved statistical models, with no runtime LLM or API key.

## Run the agent

Use Python 3.14.2. The checked platform is macOS ARM64.

```sh
python3 -m venv .venv
.venv/bin/python -I -m pip --isolated install --no-cache-dir --disable-pip-version-check -r requirements.txt
.venv/bin/python -I -m pip --isolated check
.venv/bin/python src/90_verify_delivery.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/88_serve_delivery_agent.py
```

Open http://127.0.0.1:8765/ for historical replay, `/audit` for audit records and `/experimental` for the visibly separate API experiment. Pass `--port 8766` if the default port is occupied. Stop the server with Ctrl+C. Historical replay and numerical verification require no external document downloads. The experimental section requires internet for new API captures and clearly identifies its weaker source checks.

CLI alternatives:

```sh
.venv/bin/python src/87_run_delivery_agent.py --list
.venv/bin/python src/87_run_delivery_agent.py --race-id 1121 --json
```

The agent supports the 48 admitted 2024–2025 GP after the model's fitting period. It rejects fitting-period and unsupported GP. These are historical replays of a frozen evaluation, not new independent predictions. The verifier writes/replaces `results/delivery_verification/numerical_check.json`; run records append under `results/delivery_agent_runs/`. Experimental captures use `data/experimental/runtime_cache/`, and trial forecasts use `results/experimental_forecasts/`. These writable outputs remain separate from protected study artifacts.

## Research design and result

The study admits 147 of 152 GP from 2019–2025: 56 training GP (2019–2021), 43 validation GP (2022–2023) and 48 final-test GP (2024–2025). The 2,938 driver/GP input rows include 441 podium labels in the separate labelled table. Historical predictors use 151 earlier GP /3,018 observations, including the five GP excluded as prediction examples. Their exclusion was evidence-driven, not based on prediction errors.

After a bounded pre-test search retained logistic regression C=1, both the momentum model and fitted qualifying-only reference were fitted on the same 99 development GP /1,980 rows. The model was fixed before the test was evaluated. Earlier completed test-era GP can supply later forecasts' lagged history when available by cutoff; parameters are never refitted during evaluation.

| Test metric | Momentum model | Qualifying-only model |
|---|---:|---:|
| Correct memberships out of 144 | 101 | 99 |
| Mean correct members per GP | 2.1042 | 2.0625 |
| Complete three-member podiums | 15/48 | 12/48 |
| Brier score | 0.06598104 | 0.06679893 |
| Log loss | 0.22007585 | 0.23387686 |

A hit is a selected driver belonging to the actual podium, regardless of order. The small gain does not establish general superiority or demonstrated future accuracy. Two dependent seasons, source limitations, missing ranks and cold starts constrain interpretation. Momentum measures recent results; it does not directly measure engine quality or offensive/defensive strategy. Weather and pit-stop information are not model predictors. See the [research plan](plan.md), [model description](docs/model_and_momentum.md) and [original final-test report](results/final_test_v2/report.md).

## Verification and errors

Sara checked official qualifying examples and independently recomputed membership metrics in Excel. The [manual-check record](docs/manual_checks_sara.md) separates her work from Codex's subsequent inspection. A separate [autonomous analysis](docs/guided_autonomous_comparison.md) started from the same raw files; its differing decisions, coverage and common-race results are documented without claiming a controlled guidance experiment.

A fresh-session [independent audit](results/independent_code_audit_v1/report.md) reproduced the stored metrics and identified a delivery cache defect. The [cache correction](docs/cache_fix_v5.md) preserves immutable seed snapshots and separates writable cache data. The 39-test runtime suite checks refreshed-cache operation, HTTP replay/audit access, fresh-process replay, corruption rejection and all 958 saved model probabilities/selections. Numerical verification reconstructs all 44,070 feature values. [Verification scope and evidence](docs/verification.md) distinguishes fresh installations, later environment reuse, human checks and software tests.

The [error analysis](docs/error_analysis.md) covers workflow failures, corrections and fixed-model prediction errors. The [São Paulo 2024 case](docs/sao_paulo_2024_case_study.md) investigates a shared failure while distinguishing pre-cutoff information from realised race events. Test findings have not been used for further tuning.

## Data, original sources and rights

The seven `data/raw/` CSVs are unchanged RaceData inputs from Hugging Face revision `674c2f82601365640fcd9879928365b825291324`. Their exact bytes match the same publisher's CC0-labelled GitHub snapshot. [Third-party notices](THIRD_PARTY_NOTICES.md) identify that basis and the separate Jolpica data terms.

Official FIA documents, publication records and relevant Formula1.com information were consulted during development. Their original PDFs, cached pages, screenshots and full-text/OCR captures are not reproduced because general redistribution permission was not established. The package retains numerical snapshots, source references, 1,498 original fingerprints, all 152 admission decisions and original audit manifests. It rechecks numerical integrity and rebuilds features; it does **not** rerun the native-document audit. [Exact verification scope](docs/delivery_verification_scope.md) and [inclusion decisions](docs/redistribution_review.md) explain this distinction. Hashes detect changes relative to a record, not source truth, historical publication or publisher authenticity.

## Repository structure

| Location | Contents |
|---|---|
| [AGENTS.md](AGENTS.md) | Consolidated instructions and scientific safeguards |
| [plan.md](plan.md) | Research question, hypothesis, design and interpretation |
| [data/README.md](data/README.md) | Data dictionary, units, keys, missingness and provenance |
| `data/raw/`, `data/derived/`, `data/freezes/` | Unchanged inputs, derived numerical snapshots and original manifests |
| `data/delivery/` | Numerical delivery profile, decision ledger, catalogue and lineage |
| `src/`, `models/`, `tests/`, `web/` | Runtime code, exact saved models, checks and interface |
| `research_code/` | Original analysis/audit code for inspection; some scripts need the original local evidence archive |
| `results/` | Frozen model/search/evaluation outputs and subsequent verification receipts |
| `data/process_comparison/` | Preserved autonomous numerical/code snapshot |
| `docs/` | Current analytical and methodological documentation |
| [docs/archive/](docs/archive/README.md) | Earlier document bytes, explicitly historical rather than current instructions |

This is documentation edition v6 with the unchanged `submission_numeric_v5` runtime profile. The scientific model, source decisions, numerical inputs and stored results retain their original versions. Historical records retain creation-time status fields; current documentation and verification receipts explain subsequent checks.
'''

INSTRUCTIONS = '''# Agent instructions — Sara's F1 project

These consolidated instructions describe the safeguards governing this project and its delivered runtime. They are an English handoff summary of the established rules, not a claim that this exact text was the original prompt in every session. Codex assisted with implementation; the runtime itself uses saved statistical models.

- Predict Grand Prix podium membership after qualifying, not exact finishing order or in-race outcomes.
- Never edit `data/raw/`, saved scientific models, frozen numerical snapshots, original manifests or stored evaluation outputs. Record source revisions and SHA-256 values.
- Follow [the research plan](plan.md) and [the data dictionary](data/README.md). Document methodological decisions and actual errors.
- Use only information available at the approved circuit-local cutoff. Ordinary cutoff is the qualifying-day end when the first final FIA classification is available. If the first final is later or qualifying and race share a day, use the evidenced first-final publication before the actual race start. Do not invent missing publication times.
- Construct lagged predictors only from completed earlier calendar GP and versions available by cutoff. Missing prior history must block construction. Keep evidence-based example exclusions separate from historical eligibility.
- Use stable driver/constructor IDs, not changing car numbers. Retain missing-rank/status semantics and explicit cold starts; team history resets each season.
- Keep all entrants of a GP in one chronological split. Fit preprocessing within the relevant training population. The fixed final models were fitted on 2019–2023 development data before test evaluation.
- The 2024–2025 test is consumed. Do not tune, select, refit, redefine features or change source admission using its errors. Engineering/documentation fixes must preserve scientific files.
- Report join/filter counts, reasons and key/cardinality checks. Every quantitative claim must be traceable to stored results and its recorded generator.
- Keep genuine manual checks, agent comparisons, independent audit, software tests and live prospective evidence distinct. Never invent unavailable chat/model metadata or Sara's experience.
- Distinguish predictive associations from causal explanations. Small observed gains do not establish superiority, calibration or future accuracy.
- Preserve the document-free verification scope: numerical integrity and feature reconstruction do not rerun or certify the omitted native-source audit.
- Keep the API experiment visibly separate. Write only to its runtime cache and forecast outputs; never mark API material as core-certified or rewrite the protected seed.
- Author current deliverable prose, comments and UI text in English. Preserve original historical evidence accurately and attribute source-specific rights.
- Keep credentials, private assignment files, installed environments and runtime caches outside the distributed package. Do not publish or message others without Sara's instruction.
'''

PLAN = '''# Research plan — Sara

## Question and hypothesis

Does adding recent driver results and current-season constructor momentum to qualifying position improve prediction of Grand Prix podium membership over a fitted qualifying-only reference?

The expectation is that recent competitive performance adds useful information beyond a single qualifying session. The hypothesis would not be supported on the chosen headline metric if the frozen enhanced model achieved no higher mean podium-membership hits than the reference on the held-out GP. Even a small positive difference is not proof of general superiority or causality.

## Population, timing and target

The audited study covers 2019–2025. Of 152 calendar GP, 147 are prediction examples (2,938 driver rows); five are excluded because the required qualifying evidence was not established. Exclusions were fixed independently of predictive performance. The separate historical record covers 151 earlier GP /3,018 observations, including those five events.

The target is one for each actual podium member and zero otherwise, stored separately from input-only rows. Each forecast selects three entrants. The cutoff is the actual qualifying-day end in circuit local time when the first final FIA classification is already available. Documented exceptions use the first-final publication after midnight or on a shared qualifying/race day, always before the actual race start. Publication uncertainty is not repaired with a guessed timestamp. [Original cutoff policy](data/cutoff_policy_2026_12_01.json).

## Predictors and development

Qualifying rank and a missing-rank indicator are combined with five driver and eight team historical statistics. Driver form uses the last five recorded prior entries, potentially crossing seasons within the data window. Team recent form uses the last five prior team GP of the current season; season momentum resets each year. NC/DQ/DNS ranks remain missing. Stable IDs identify entrants and teams; identity, current-race outcome, pit stops, final grid and realised weather are not learned features.

The initial chronological partitions are 56 training GP (2019–2021), 43 validation GP (2022–2023) and 48 test GP (2024–2025). A fixed four-variant comparison and one bounded search preceded the test. The bounded search considered seven configurations using original-training chronological folds and one validation challenger, then stopped under the recorded gate. The challenger failed; logistic C=1 was retained. Both final models were fitted on the same 99 development GP /1,980 rows before the test. Median imputation and standardisation were fitted within each permitted fitting population. [Search specification](data/model_spec_momentum_v2.json), [search report](results/model_search_v2/report.md).

## Evaluation and finding

The primary measure is mean members correctly selected per GP; secondary measures are complete three-member podium share, Brier score and log loss. The fixed test produced 101 versus 99 correct memberships out of 144 and 15 versus 12 complete podiums across 48 GP. Seven GP improved, five worsened and 36 tied. The modest descriptive gain is limited to this evaluation; no significance, formal calibration or established future-accuracy claim is made. The test is consumed and cannot guide another model search.

Earlier completed test-era races can legitimately supply later forecasts' lagged history when available by cutoff, without parameter refitting. This is sequential forecasting, not independent observations or training on the current target.

## Process and verification

The guided work includes Sara's methodological interventions and source/Excel checks. A separate autonomous project started from the same raw inputs with external-source access; its coverage and decisions differ, so the [retrospective comparison](docs/guided_autonomous_comparison.md) does not isolate a causal effect of guidance. The [fresh-session audit](results/independent_code_audit_v1/report.md) checked stored metrics and scientific paths, and found the subsequently corrected cache defect. [Verification](docs/verification.md) records clean execution, corruption guards, feature reconstruction and frozen replay checks.

## Scope and limitations

Four historical routes use corroborated provisional values; Britain 2021 uses a dated-report route with weaker first-posting evidence. Source omissions, five example exclusions, missing ranks and cold starts remain disclosed. Momentum is not a direct measure of engine changes or team strategy. Weather and strategy were considered but were not admitted as verified model inputs. The separate experimental API section has structural checks and weaker provenance, not demonstrated future accuracy. [Data dictionary](data/README.md), [source scope](docs/delivery_verification_scope.md), [error analysis](docs/error_analysis.md).
'''

MODEL = '''# Model and momentum

The final predictor combines two qualifying features with five driver and eight team historical statistics. The [data dictionary](../data/README.md) gives every field and unit. The implementation uses median imputation, standardisation and logistic regression C=1, maximum 2,000 iterations and seed42. The fitted qualifying-only model uses the same preprocessing approach and development population with its two qualifying features. A deterministic top-three ranking yields membership selections; the three probabilities need not sum to three and do not predict the podium order.

## Time-safe historical construction

For each target GP, `momentum.py` requires a historical version available by cutoff for every earlier calendar GP. It chooses the latest recorded available version; missing history, ambiguous versions and inconsistent ranks/statuses block construction. Current-GP outcomes cannot enter its own features. Historical flags retain the original audit's provenance, not a fresh native-document certification by the delivered runtime.

Driver statistics use the last five recorded entries for the same stable ID. Team recent statistics use the last five prior team GP in the current season; per-GP shares/means receive equal GP weight. Team season statistics use all earlier team GP of that year. Team history resets every season; new drivers/teams have explicit counts and missing means rather than invented zero finishing ranks. NC/DQ/DNS contribute unclassified observations with missing classified ranks.

## Selection and fitting

The initial comparison considered qualifying only, qualifying plus driver form, qualifying plus team form and their combination. A subsequently bounded pre-test search used seven fixed configurations, two original-training chronological folds and one validation challenger. The challenger failed its prewritten gate, retaining the combined logistic model. The selected model and reference were then fitted on 99 development GP /1,980 rows, before consuming the 48-GP test. [Original search report](../results/model_search_v2/report.md), [model freeze](../data/freezes/2019_2025_final_model_v2.json).

The original chronological partitions remain 2019–2021 training, 2022–2023 validation and 2024–2025 test. Earlier published test-era outcomes may inform later test forecasts as lagged history, with parameters fixed. No post-test tuning or source admission change was made.

## Results and interpretation

Momentum identifies101/144 podium memberships versus99/144 for the reference, with15/48 versus12/48 complete member sets. These are descriptive results for two dependent seasons; the gain is small. Probabilistic losses and complete-podium counts are distinct from the primary mean-hit measure. [Final report](../results/final_test_v2/report.md) and [error analysis](error_analysis.md) retain unfavourable examples and limitations.

The model does not measure offensive/defensive strategy or engine performance directly. Weather, pit stops and final-grid changes are not current-GP predictors. The separate experimental section reuses the saved model with weaker, explicitly labelled API inputs; synthetic software tests do not establish real future accuracy.

## Reproduction

Use the README's scripts87/88 for replay/server and script90 for numerical verification. These reuse unchanged scoring helpers and saved models. Original modelling implementations are inspection copies under `research_code/`; they may require non-distributed development inputs. Running them is not required for delivered inference and must not be used to retune the consumed test. [Verification guide](verification.md).
'''

CLEAN = '''# Clean execution and packaged runtime

Two forms of execution evidence are retained: a fresh installation for the original runtime and the first document-free delivery, and later regression checks for the cache-safe runtime using that isolated environment. They are not represented as the same run.

On 2 December2026, the original checked copy used a newly created Python3.14.2 environment on macOS ARM64, with19 pinned dependencies downloaded without pip cache. The32 selected tests, all48 historical replays, seven manifest-verification commands and actual server entry point passed after adding11 unchanged transitive imports missing from the first copy. The initial failure and correction remain recorded. [Original check records](../results/clean_execution_v1/), [historical narrative](archive/v5/clean_execution.md).

The first document-free delivery also received a fresh isolated dependency installation and35 passing tests. The later cache correction used this existing isolated environment, with39 passing tests and extracted-ZIP checks; it did not claim a new installation or another platform. [V4 records](../results/delivery_release_v4/), [v5 records](../results/delivery_release_v5/), [cache correction](cache_fix_v5.md).

## Current portable commands

Use the [README installation and startup commands](../README.md). The portable entry points are `src/87_run_delivery_agent.py`, `src/88_serve_delivery_agent.py` and `src/90_verify_delivery.py`. Historical replay works from delivered numerical artifacts without external source downloads or a Desktop copy of the autonomous project. Only new experimental API updates need internet. The verifier writes/replaces `results/delivery_verification/numerical_check.json` and requires a writable output directory.

The numerical profile does not rerun omitted native documents or recreate original source collection/training. Original research scripts are supplied for inspection and may require the local evidence archive. The delivered runtime's39 tests include saved-probability replay, strict missing-history rejection, corruption-before-model-load, API cutoff/availability guards and separate HTTP routes. No public API response or prospective forecast was required by these checks.

The documentation-only v6 edition retains all v5 runtime, model and numerical result bytes. Its own package/link/integrity receipts are recorded under `results/submission_documents_v6/`. Checks are scoped to the tested platform and recorded versions, not an assurance of all possible environments or live API availability.
'''

VERIFICATION = '''# Verification map

Verification combines source checks, Sara's calculations, independent analysis review and software regression. Each answers a different question; none proves universal correctness.

| Evidence | What it establishes | Limits / record |
|---|---|---|
| Qualifying/source decisions | Recorded pre-cutoff inputs, source-backed corrections and152 admission/exclusion decisions | Native documents are not distributed or newly audited by replay; [scope](delivery_verification_scope.md), [decision ledger](../data/delivery/race_decisions.csv) |
| Historical audit | Recorded151 prior-GP versions /3,018 observations and time-safe lag construction | Four provisional-value routes and Britain2021 dated-report evidence remain explicit; [history report](../results/historical_values_v1_report.md) |
| Sara's source and Excel checks | Her official-document examples and membership-metric recomputation, separately technically reviewed | No human probability-score check or native Excel refresh claimed; [record](manual_checks_sara.md) |
| Autonomous analysis | A real separate run from the same original raw inputs and a numerical review of common races | Retrospective and unequal methods/coverage, not a controlled guidance experiment; [comparison](guided_autonomous_comparison.md) |
| Fresh-session audit | Independent stored-metric recomputation and sampled source/code review, exposing cache finding D01 | Not blind, no exhaustive source re-audit or retraining; [original report](../results/independent_code_audit_v1/report.md) |
| Clean installation | Original and first document-free runtime executed with newly installed pinned dependencies | macOS ARM64, Python3.14.2; later v5/v6 checks reused the isolated environment; [execution](clean_execution.md) |
| Cache regression and replay |39 tests, successful mocked refresh, replay/audit HTTP access, fresh-interpreter replay, corruption rejection and958 saved probability/pick matches | Synthetic responses, no live prospective accuracy; [v5 checks](../results/delivery_release_v5/candidate_checks.json), [test log](../results/delivery_release_v5/candidate_tests.txt) |
| Numerical verifier | Rebuilds44,070 feature values, recalculates101/99 membership totals and recorded proper scores | No fitting/inference in the numerical checker and no source-content re-audit; [receipt](../results/delivery_release_v5/candidate_numerical_check.json) |

## Independent findings and dispositions

D01 was a confirmed high-severity operational defect in v4: refreshing the optional cache changed a pinned file and blocked replay/startup. V5 separates immutable seed snapshots from the writable cache; body hashes and cutoff gates remain enforced. The [fix record](cache_fix_v5.md) and regression evidence document the correction. The v6 documentation edition retains that same runtime.

R01 identifies weaker posting-time evidence for the Britain2021 dated report. R02 identifies a potential experimental incomplete-entrant-roster risk despite structural/round coverage checks. These remain limitations, not fixes credited to the cache change. W01's progress wording now describes numerical artifacts; current README/setup and receipt-write documentation address the presentation issues W02/W03. [Original findings](../results/independent_code_audit_v1/findings.json) remain unchanged.

## Reading original records

Original reports, manifests, autonomous snapshot and audit outputs retain their creation-time wording and fields. For example, the frozen evaluation's human-check flag predates Sara's later completed spreadsheet check. Earlier documentation is collected under [the historical archive](archive/README.md); its old statuses and paths are not current instructions. Current guides describe subsequent work without silently rewriting the evidence.

All recorded scientific outputs are unchanged by cache and documentation revisions. Historical replay reproduces a consumed evaluation, not a new held-out test. The package contains no proof of real future performance, formal calibration, causal weather/strategy effects or statistically established superiority.
'''

RIGHTS = '''# Repository contents and source-specific rights

The distribution separates raw publisher data, project-authored analysis, experimental API material and native source publications. This is a documented inclusion assessment, not a universal legal opinion or a blanket licence for every file.

| Material | Distribution treatment |
|---|---|
| Seven original RaceData CSVs | Exact bytes retained with revision/hash metadata and the publisher's CC0 dedication. The same publisher's GitHub commit `fdaf8bc9db917b9e44a6caeb0447282ebccee9f2` matches all seven HF inputs; the HF card itself has no licence field. |
| Saved models, project numerical snapshots, predictions and authored analysis | Retained with provenance and clear transformation labels; no claim that official-source corrections are unmodified publisher originals or that unrelated rights are waived. |
| Jolpica JSON seed snapshots | Retained separately with endpoint, retrieval time, hash and CC BY-NC-SA4.0 attribution/conditions. Operational cache data are not bundled. |
| FIA/F1 PDFs, captured HTML, screenshots and full article/OCR text | Original copies retained locally, omitted from this distribution because general redistribution permission was not established. References and fingerprints remain. |
| Sara's original Excel workbooks | Original private evidence retained locally; English verification narrative and numerical/formula-review receipts included. No native Excel refresh is claimed. |
| Autonomous project | Selected preserved numerical/code snapshot and results included; native third-party evidence bodies are not mirrored. |
| Installed environments, bytecode, runtime caches, credentials and private assignment material | Excluded. Dependencies are installed from the pinned requirements. |

The native-source omission is handled by a separately identified numerical profile, not by disabling checks in the original full-audit environment. It preserves the same model, inputs and results while disclosing that source bodies/publication evidence are not rechecked. The original source catalogue retains1,498 fingerprints; the152-GP ledger and151 historical version references preserve the computational decisions. [Verification scope](delivery_verification_scope.md).

[Third-party notices](../THIRD_PARTY_NOTICES.md) retain source declarations and applicable distinctions. Publisher references: [RaceData README](https://github.com/TracingInsights/RaceData), [publisher licence](https://github.com/TracingInsights/RaceData/blob/main/LICENSE), [FIA terms reviewed](https://www.fia.com/file/83930/download), [Formula1.com notices](https://www.formula1.com/en/information/legal-notices.7egvZU48hzrypubGBNcQKt), [Jolpica API terms](https://github.com/jolpica/jolpica-f1/blob/main/TERMS.md). These are the recorded review sources; this documentation revision did not claim a new legal assessment or live terms check. Private repository settings or educational purpose do not automatically supply redistribution permission.

The package's integrity profile is the explicit included-file list. Its documentation edition is separate from unchanged scientific/runtime versions. The original full-archive collection and earlier assessment are preserved as historical records, rather than presented as outstanding distribution work. [Earlier assessment](archive/v5/redistribution_review.md).
'''

DEVELOPMENT = '''# Development error record

The [current error analysis](error_analysis.md) consolidates consequential workflow mistakes, corrections, evidence and residual limits, together with fixed-model prediction errors. It includes the independent cache finding and its tested correction.

The [original development chronology](archive/v5/development_error_log.md) preserves the earlier E-identifiers and original wording byte for byte. It is an historical record: statements about work being unresolved at that time are not current task instructions. The [verification map](verification.md) identifies completed subsequent checks and their scope. No historical run, source decision or result was rewritten to make the record appear error-free.
'''

SCOPE = '''# What was verified and what is included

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

Runtime profile `submission_numeric_v5` is unchanged in documentation edition v6. Entry points are `src/87_run_delivery_agent.py`, `src/88_serve_delivery_agent.py` and `src/90_verify_delivery.py`. The original full-audit verifier is not patched to ignore missing documents. Original manifests retain their original bytes as lineage and are not advertised as portable full-document re-audit commands.

Four corroborated provisional historical routes and the Britain2021 dated-report route remain. The five excluded prediction examples remain in prior history. Original `certified` flags describe audit-origin provenance, not fresh source certification. Hashes detect changes relative to records; they do not prove source truth, publication time, publisher authenticity or legal rights.

## Inspecting the work

The Audit and evidence page exposes numerical integrity, the race decision ledger, source catalogue, current guides and independent review. [Verification](verification.md) distinguishes human checks, independent audit, clean installation, later regression tests and their limits. [Error analysis](error_analysis.md) records failures and corrections; [the source notices](../THIRD_PARTY_NOTICES.md) distinguish source-specific rights.

Archived reports retain creation-time states. For instance, a frozen evaluation's human-check flag predates Sara's later completed Excel check. Current guides document the subsequent check without modifying historical result bytes. Historical documentation is explicitly separated under [the archive](archive/README.md).

## Experimental section

The optional API section is visually and scientifically separate. It reuses fixed estimators with weaker, disclosed source verification. Its gate checks prior-round coverage and entrant structural plausibility, not an independently reconciled complete entrant roster. Immutable seed snapshots remain protected; the writable runtime cache is separate and each captured body is hash-checked on read. No prospective accuracy is demonstrated by synthetic tests.

No numerical input, source admission, feature definition, fitting population, scientific parameter or stored prediction changed in the cache/documentation revisions. The test remains consumed; no further tuning is justified by its errors.
'''

CACHE = '''# Cache correction following independent audit

The independent fresh-session review found D01, a high-severity operational defect in the earlier v4 package. A successful experimental API refresh changed an index pinned by delivery integrity, blocking historical replay, audit endpoints and a fresh startup. Stored scientific files were unaffected. [Original findings](../results/independent_code_audit_v1/findings.json).

V5 retains the seed index and response bodies under `data/experimental/jolpica/` as immutable artifacts and initializes a separate writable store under `data/experimental/runtime_cache/jolpica/`. The delivery server explicitly injects `DeliveryFeed` into the experimental section. Existing runtime stores are not silently reseeded; corrupted bodies fail their recorded hash check. Snapshot filenames must match the content identity. Retrieval-time, cutoff, pagination and request limits remain unchanged. Documentation edition v6 preserves this exact runtime code.

The39-test suite passes on the checked package and extracted copy. The cache regression uses a successful mocked calendar response through HTTP, followed by historical replay and audit access, and then a fresh interpreter for replay/cache reuse. Tests also reject corrupted runtime bodies, invalid filenames, late fetches and immutable corruption before model loading. All958 frozen model probabilities/selections and44,070 reconstructed feature values match. [Check record](../results/delivery_release_v5/candidate_checks.json), [test log](../results/delivery_release_v5/candidate_tests.txt), [numerical receipt](../results/delivery_release_v5/candidate_numerical_check.json).

These later checks reuse the isolated dependency environment; no additional fresh installation, cross-platform run or live Jolpica availability test is claimed. New captures and runtime records are excluded from the delivery fingerprint and ZIP. A per-body hash checks consistency against recorded metadata, not external truth or independently attested acquisition time. The audit's Britain2021 publication caveat and experimental entrant-roster limitation remain disclosed. No model refit, new source admission or prospective forecast was performed.
'''

# Field descriptions are authored against the actual unchanged headers below.
RAW = {
'circuitId': ('Circuit identifier; joins races to circuits', 'identifier'),
'circuitRef': ('Publisher circuit slug', 'text'), 'name': ('Published entity or event name', 'text'),
'location': ('Circuit city/locality', 'text'), 'country': ('Circuit country', 'text'),
'lat': ('Latitude', 'decimal degrees'), 'lng': ('Longitude', 'decimal degrees'), 'alt': ('Circuit altitude', 'metres'),
'url': ('Publisher reference URL; not evidence of version availability', 'URL'),
'constructorId': ('Stable publisher constructor identifier', 'identifier'), 'constructorRef': ('Publisher constructor slug', 'text'),
'nationality': ('Publisher nationality label', 'text'), 'driverId': ('Stable publisher driver identifier', 'identifier'),
'driverRef': ('Publisher driver slug', 'text'), 'number': ('Car/permanent number as recorded in this table; not a stable join key', 'integer/text'),
'code': ('Abbreviated driver code', 'text'), 'forename': ('Given name; display lookup, not predictor', 'text'),
'surname': ('Family name; display lookup, not predictor', 'text'), 'dob': ('Date of birth; not predictor', 'YYYY-MM-DD'),
'raceId': ('Publisher Grand Prix identifier', 'identifier'), 'stop': ('Sequential stop number for a driver in that GP', 'count'),
'lap': ('Lap of the stop', 'lap number'), 'duration': ('Published pit-stop duration string', 'seconds/formatted duration'),
'milliseconds': ('Elapsed duration in milliseconds; interpretation depends on table', 'milliseconds'),
'qualifyId': ('Publisher qualifying-record key', 'identifier'), 'position': ('Published rank; original source/status semantics must be checked', 'ordinal rank'),
'q1': ('Best Q1 lap-time string', 'minutes:seconds.milliseconds'), 'q2': ('Best Q2 lap-time string', 'minutes:seconds.milliseconds'),
'q3': ('Best Q3 lap-time string', 'minutes:seconds.milliseconds'),
'year': ('Championship season', 'year'), 'round': ('GP round within season', 'ordinal round'),
'date': ('Published race date; source calendar conventions require circuit-local reconciliation', 'YYYY-MM-DD'),
'resultId': ('Publisher result-record key', 'identifier'), 'grid': ('Starting-grid rank; not a current-GP predictor', 'ordinal rank'),
'positionText': ('Publisher display classification/status', 'text'), 'positionOrder': ('Publisher sorting position including unclassified entries; not an official classified rank substitute', 'ordinal order'),
'points': ('Championship points in this result', 'points'), 'laps': ('Completed laps', 'count'),
'fastestLap': ('Lap number of fastest lap', 'lap number'), 'rank': ('Fastest-lap ranking', 'ordinal rank'),
'fastestLapTime': ('Fastest-lap duration string', 'minutes:seconds.milliseconds'),
'fastestLapSpeed': ('Average speed on fastest lap', 'kilometres/hour'),
'statusId': ('Publisher status identifier; status lookup table not supplied in these seven inputs', 'identifier'),
}
DERIVED = {
'split': ('Original chronological partition: train, validation or test', 'category'),
'qualifying_position': ('Source-verified qualifying rank, blank for unranked status; not final starting grid', 'ordinal rank'),
'qualifying_position_missing': ('One when qualifying rank is missing, otherwise zero', 'binary'),
'qualifying_status': ('Recorded rank/status interpretation from qualifying audit', 'category'),
'qualifying_day_local': ('Actual qualifying date in circuit local time', 'YYYY-MM-DD'),
'cutoff_local': ('Approved prediction cutoff with timezone offset', 'ISO 8601 timestamp'),
'classification_file': ('Retained native qualifying evidence path; body omitted from delivery', 'source path'),
'classification_source_url': ('Original qualifying evidence URL', 'URL'),
'classification_sha256': ('Original qualifying evidence fingerprint', 'SHA-256'),
'population_update_source_url': ('Evidence for pre-cutoff roster exception when applicable', 'URL/blank'),
'input_audit_passed': ('Original input-audit flag, one for admitted rows', 'binary provenance flag'),
'final_model_eligible': ('Eligibility flag recorded in the frozen input selection; not a model score', 'binary flag'),
'podium': ('Outcome label, one for actual podium member; never a same-GP predictor', 'binary target'),
'target_verified': ('Original target-audit flag', 'binary provenance flag'),
'target_source_url': ('Official target evidence URL', 'URL'), 'target_source_file': ('Original target evidence path; body omitted', 'source path'),
'target_source_sha256': ('Original target evidence fingerprint', 'SHA-256'),
'driver_recent_mean_classified_finish': ('Mean numeric classified rank in last five recorded driver entries', 'mean rank/blank'),
'driver_recent_podium_rate': ('Podium share in those driver entries', 'share 0–1/blank'),
'driver_recent_unclassified_rate': ('Share without numeric classified rank in those entries', 'share 0–1/blank'),
'driver_history_count': ('Recorded prior driver entries used, at most five', 'count'),
'driver_classified_history_count': ('Those entries with numeric classified rank', 'count'),
'team_recent_mean_classified_finish': ('Mean of per-GP mean classified ranks over last five current-season team GP with numeric ranks', 'mean rank/blank'),
'team_recent_podium_rate': ('Mean per-GP team entrant podium share over recent GP', 'share 0–1/blank'),
'team_recent_unclassified_rate': ('Mean per-GP team entrant unclassified share over recent GP', 'share 0–1/blank'),
'team_history_gp_count': ('Recent current-season team GP used, at most five', 'count'),
'team_recent_classified_gp_count': ('Recent team GP with at least one classified entrant', 'count'),
'team_recent_entry_count': ('Team entrant observations across recent GP', 'count'),
'team_season_podium_rate': ('Mean per-GP team entrant podium share across prior team GP this season', 'share 0–1/blank'),
'team_season_gp_count': ('Prior current-season GP containing the team', 'count'),
'history_raceIds': ('Contributing historical GP, calendar-ordered and pipe-delimited', 'identifier list'),
'history_version_ids': ('Corresponding historical version identifiers', 'version list'),
'history_latest_publication': ('Latest contributing version availability timestamp', 'ISO 8601 timestamp/blank'),
'momentum_verified': ('Original feature verification flag', 'binary provenance flag'),
'feature_version': ('Frozen feature-build version identifier', 'text'),
}


def make_dictionary():
    text = '''# Data dictionary and provenance

## Sources and populations

The seven raw RaceData CSVs retain their original bytes and headers. Source revision, URLs and hashes are in [the input manifest](../results/data_manifest.json); source-specific rights are in [the notices](../THIRD_PARTY_NOTICES.md). Raw data can contain publication/version discrepancies; source-verified corrections are stored only in derived tables.

The audited calendar is2019–2025 (152 GP). Prediction inputs contain147 GP /2,938 driver rows, split56/43/48 GP across2019–2021 /2022–2023 /2024–2025. The separate labelled core adds441 positive targets. Historical numerical versions cover151 prior GP /3,018 entrant observations. The five excluded prediction examples remain eligible prior history.

## Keys, units and missingness

Raw IDs are publisher identifiers, not measurements. Join by stable race/driver/constructor/circuit IDs with explicit cardinality checks. Car numbers can change; they are not identity keys. Raw backslash-N sentinels (including doubled-backslash variants) denote missing values; a literal N is not automatically missing. Derived numeric blanks retain missingness. NC/DQ/DNS entries have no fabricated classified rank. Time strings are interpreted in their table/session context; raw calendar dates and clocks are not trusted as circuit-local cutoff proof.

`pit_stops.csv` is part of the original seven-file snapshot but is not used as a current-GP predictor. Display names, nationalities, birth dates, URLs, current-GP race outcomes, points, laps and starting grid are not learned predictors. Only the15 explicitly selected qualifying/momentum columns enter the enhanced model.

## Raw table fields
'''
    for p in sorted((DEST / 'data/raw').glob('*.csv')):
        with p.open(newline='') as f: fields = next(csv.reader(f))
        text += '\n### `' + p.name + '`\n\n| Field | Meaning | Unit / format |\n|---|---|---|\n'
        for name in fields:
            if name == 'time':
                value = ('Pit-stop clock time, not an independently certified availability timestamp', 'HH:MM:SS') if p.stem == 'pit_stops' else ('Published result elapsed time or gap string', 'formatted duration/text') if p.stem == 'results' else ('Published race start clock, generally UTC; reconcile documented calendar exceptions', 'HH:MM:SS/blank')
            elif name.endswith('_date'): value = ('Scheduled ' + name[:-5].replace('_', ' ') + ' date as published', 'YYYY-MM-DD/blank')
            elif name.endswith('_time'): value = ('Scheduled ' + name[:-5].replace('_', ' ') + ' clock as published', 'HH:MM:SS/blank')
            else: value = RAW[name]
            text += f'| `{name}` | {value[0]} | {value[1]} |\n'
    text += '''
## Derived prediction tables

- `derived/2019_2025_verified_inputs_v3.csv`:2,938 input-only driver/GP rows, key `(raceId, driverId)`.
- `derived/2019_2025_verified_core_v3.csv`:same keys/inputs plus audited targets; labels are separate from inference.
- `derived/2019_2025_momentum_features_v1.csv`:same input keys plus lagged features and contributing-version provenance.

The dictionary below covers the union of actual delivered CSV headers. Shared raw identity fields retain the definitions above. Provenance, status flags and target fields are not automatically eligible learned features.

| Field | Meaning | Unit / format |
|---|---|---|
'''
    fields = []
    for p in sorted((DEST / 'data/derived').glob('*.csv')):
        with p.open(newline='') as f:
            for name in next(csv.reader(f)):
                if name not in fields: fields.append(name)
    for name in fields:
        description, unit = DERIVED[name] if name in DERIVED else RAW[name]
        text += f'| `{name}` | {description} | {unit} |\n'
    text += '''
## Historical JSON versions

`derived/2019_2025_historical_versions_v1.json` contains top-level `history_version`, `policy_file` and `versions`. Each version records `raceId`, `year`, `round`, `version_id`, `published_at`, `publication_utc_earliest`, `first_applicable_prediction`, `certified`, `source_sha256`, `rows` and `payload`. Availability timestamps are timezone-aware; `rows` is a population count. `certified` retains the original audit's flag and does not mean this runtime rechecked omitted native documents. The payload records the race, availability instant and entrant rows with stable driver/constructor IDs, numeric `position` or blank, `result_status`, source path and source hash. Allowed statuses are classified, not_classified, disqualified and did_not_start; only classified rows have a numeric rank. The source hash distinguishes a structured payload fingerprint from the native source fingerprints on individual rows.

Four historical routes retain corroborated provisional values and Britain2021 uses a dated-report availability route. The engine requires a version available by cutoff for every preceding calendar GP, including events excluded as prediction examples. Driver history can cross seasons within this window; team history resets annually. See [the historical source policy](historical_source_policy_v1.json), [model guide](../docs/model_and_momentum.md) and [verification scope](../docs/delivery_verification_scope.md).

## Other delivered data

`delivery/race_decisions.csv` records the152-GP admission/exclusion and history references. `delivery/original_artifact_catalogue.csv` records1,498 original paths, hashes, sizes, available URLs and inclusion/omission reasons. Original manifests under `freezes/` retain their exact bytes as lineage. Some refer to omitted bodies and are not portable full-audit entry points; use script90 for numerical verification.

`experimental/jolpica/` contains immutable seed API snapshots with source/time/hash metadata and a separate data notice. `experimental/runtime_cache/` is the writable working store, generated after extraction and excluded from the ZIP. Experimental values do not become core-certified data; structural/round checks do not independently establish a complete entrant roster. [Source notice](experimental/NOTICE.md).
'''
    write('data/README.md', text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--finalize', action='store_true')
    finalize() if parser.parse_args().finalize else build()
