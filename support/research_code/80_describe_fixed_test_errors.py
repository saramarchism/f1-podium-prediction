"""Describe frozen predictions; never fit, rescore a model or change test admission."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/final_error_analysis_v1'
FREEZE = 'data/freezes/2019_2025_final_test_v2.json'


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with (ROOT / path).open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def verified_inputs():
    manifest = json.loads((ROOT / FREEZE).read_text())
    require(manifest['test_consumed'] and manifest['no_post_test_tuning'], 'Test policy mismatch')
    for path, digest in manifest['source_sha256'].items():
        require(sha(path) == digest, f'Frozen input changed: {path}')
    return manifest


def index(rows):
    output = {}
    for row in rows:
        key = (int(row['raceId']), int(row['driverId']))
        require(key not in output, f'Duplicate prediction: {key}')
        require(row['top3_pick'] in ('0', '1') and row['podium'] in ('0', '1'), f'Invalid indicators: {key}')
        probability = float(row['probability'])
        require(math.isfinite(probability) and 0 <= probability <= 1, f'Invalid probability: {key}')
        output[key] = row
    return output


def metrics(rows):
    rows = list(rows)
    groups = defaultdict(list)
    for row in rows:
        groups[int(row['raceId'])].append(row)
    hits = []
    for rid, group in groups.items():
        require(sum(int(r['top3_pick']) for r in group) == 3, f'Not three picks: {rid}')
        require(sum(int(r['podium']) for r in group) == 3, f'Not three targets: {rid}')
        hits.append(sum(int(r['top3_pick']) * int(r['podium']) for r in group))
    eps = 2.220446049250313e-16  # float64 epsilon, matching the original sklearn clipping.
    loss = []
    for r in rows:
        y = int(r['podium'])
        p = min(1 - eps, max(eps, float(r['probability'])))
        loss.append(-y * math.log(p) - (1 - y) * math.log1p(-p))
    return dict(races=len(groups), driver_rows=len(rows), hits=sum(hits),
                complete_podiums=hits.count(3), mean_hits=sum(hits) / len(hits),
                complete_share=hits.count(3) / len(hits),
                hit_distribution={str(h): hits.count(h) for h in range(4)},
                brier=sum((float(r['probability']) - int(r['podium'])) ** 2 for r in rows) / len(rows),
                log_loss=sum(loss) / len(rows))


def names(group, predicate):
    return '; '.join(r['driver'] for r in sorted(group, key=lambda r: int(r['driverId'])) if predicate(r))


def write_csv(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    freeze = verified_inputs()
    inputs = ['results/final_test_v2/driver_error_details.csv',
              'results/final_test_v2/reference_predictions.csv',
              'results/final_test_v2/by_race.csv', 'results/final_test_v2/summary.json', FREEZE]
    before = {path: sha(path) for path in inputs}
    selected = index(read(inputs[0]))
    reference = index(read(inputs[1]))
    require(selected.keys() == reference.keys(), 'Models have different populations')
    groups = defaultdict(list)
    errors = []
    for key, row in selected.items():
        other = reference[key]
        require((row['year'], row['podium']) == (other['year'], other['podium']), f'Target mismatch: {key}')
        pick, target = int(row['top3_pick']), int(row['podium'])
        expected = ('correct_podium' if pick else 'missed_podium') if target else ('false_positive' if pick else 'correct_non_podium')
        require(row['error_type'] == expected, f'Error label mismatch: {key}')
        groups[key[0]].append(row)
        if pick != target:
            errors.append(dict(raceId=key[0], driverId=key[1], year=row['year'],
                race=row['name'], driver=row['driver'], error_type=row['error_type'],
                probability=float(row['probability']), reference_probability=float(other['probability']),
                reference_pick=int(other['top3_pick']), podium=target))
    existing = {int(r['raceId']): r for r in read(inputs[2])}
    require(groups.keys() == existing.keys(), 'Per-race population mismatch')
    per_race = []
    for rid, group in sorted(groups.items()):
        own = metrics(group)
        other_rows = [reference[(rid, int(row['driverId']))] for row in group]
        ref = metrics(other_rows)
        delta = own['hits'] - ref['hits']
        require((own['hits'], ref['hits'], delta) == tuple(int(existing[rid][c]) for c in
            ['podium_hits', 'baseline_hits', 'hit_difference']), f'Per-race count mismatch: {rid}')
        for field in ('year', 'name'):
            require(len({r[field] for r in group}) == 1, f'Inconsistent race metadata: {rid}')
        per_race.append(dict(raceId=rid, year=int(group[0]['year']), race=group[0]['name'],
            model_hits=own['hits'], reference_hits=ref['hits'], hit_difference=delta,
            actual_members=names(group, lambda r: r['podium'] == '1'),
            model_picks=names(group, lambda r: r['top3_pick'] == '1'),
            reference_picks=names(group, lambda r: reference[(rid, int(r['driverId']))]['top3_pick'] == '1'),
            missed_members=names(group, lambda r: r['error_type'] == 'missed_podium'),
            false_positive_picks=names(group, lambda r: r['error_type'] == 'false_positive'),
            model_brier=own['brier'], reference_brier=ref['brier']))
    own, ref = metrics(selected.values()), metrics(reference.values())
    stored = json.loads((ROOT / inputs[3]).read_text())
    for computed, label in [(own, 'model_metrics'), (ref, 'reference_metrics')]:
        for ours, original in [('mean_hits', 'mean_podium_hits_out_of_3'),
                ('complete_share', 'exact_podium_membership_rate'), ('brier', 'brier'), ('log_loss', 'log_loss')]:
            require(math.isclose(computed[ours], stored[label][original], rel_tol=0, abs_tol=1e-12),
                    f'Summary mismatch: {label}/{ours}')
        for field in ['races', 'driver_rows']:
            require(computed[field] == stored[label][field], f'Summary mismatch: {label}/{field}')
    counts = dict(hits=own['hits'], baseline_hits=ref['hits'], exact_podium_gp=own['complete_podiums'],
        baseline_exact_podium_gp=ref['complete_podiums'],
        missed_podium_drivers=sum(r['error_type'] == 'missed_podium' for r in errors),
        false_positives=sum(r['error_type'] == 'false_positive' for r in errors),
        improved_gp=sum(r['hit_difference'] > 0 for r in per_race),
        worsened_gp=sum(r['hit_difference'] < 0 for r in per_race),
        unchanged_gp=sum(r['hit_difference'] == 0 for r in per_race))
    require(counts == stored['counts'], 'Original count summary mismatch')
    by_year = {str(year): dict(model=metrics(r for r in selected.values() if int(r['year']) == year),
                             reference=metrics(r for r in reference.values() if int(r['year']) == year))
               for year in sorted({int(r['year']) for r in selected.values()})}
    errors.sort(key=lambda r: (r['raceId'], r['driverId']))
    summary = dict(analysis='post-hoc description of fixed test outputs',
        generator='src/80_describe_fixed_test_errors.py', model=own, reference=ref, counts=counts,
        by_year=by_year, models_fitted=False, predictions_regenerated=False,
        exclusions_changed=False, causal_explanations_verified=False,
        independent_fresh_session=False, manual_check_repeated=False,
        uncertainty_intervals_computed=False)
    lines = ['# Fixed-test prediction error analysis', '',
        'Generator: `src/80_describe_fixed_test_errors.py`. This is a post-hoc description of the existing consumed test, not another model evaluation, a fresh-session audit or a new human check. No fitting, inference, threshold search, source admission or exclusion occurs.', '',
        '## Definitions and verification', '',
        'A hit is a selected driver who belongs to the actual podium. A miss is an actual podium driver not selected; a false positive is a selected driver outside the actual podium. Complete membership means all three correct, irrespective of finishing order. Driver identities join on raceId/driverId; names are display metadata.', '',
        'Both tables have the same unique driver keys and targets. Every GP has three selected drivers and three targets. Row-level error labels, every GP count, aggregate membership metrics, Brier and clipped log loss agree with frozen script70 outputs (floating-point tolerance 1e-12). The existing test manifest hashes are checked before and after generation. This does not re-audit the sporting sources.', '',
        '| Measure | Momentum | Qualifying reference |', '|---|---:|---:|',
        f"| Correct memberships / {3 * own['races']} | {own['hits']} | {ref['hits']} |",
        f"| Mean hits / GP | {own['mean_hits']:.6f} | {ref['mean_hits']:.6f} |",
        f"| Complete membership / {own['races']} GP | {own['complete_podiums']} | {ref['complete_podiums']} |",
        f"| Complete share | {own['complete_share']:.2%} | {ref['complete_share']:.2%} |",
        f"| Brier (lower is better) | {own['brier']:.8f} | {ref['brier']:.8f} |",
        f"| Log loss (lower is better) | {own['log_loss']:.8f} | {ref['log_loss']:.8f} |", '',
        '## How often does the whole prediction fail?', '',
        '| Correct members in a GP | Momentum GP | Reference GP |', '|---|---:|---:|']
    for hit in range(4):
        lines.append(f"| {hit} | {own['hit_distribution'][str(hit)]} | {ref['hit_distribution'][str(hit)]} |")
    lines += ['', f"The momentum model has {counts['missed_podium_drivers']} misses and {counts['false_positives']} false positives. Their equality follows from selecting three drivers against three actual podium members; they are paired selection errors, not independent mistakes. Correct non-podium rows are not headline evidence because most entrants do not reach the podium.", '',
        '## Season comparison', '', '| Season | Momentum hits | Reference hits | Momentum complete GP | Reference complete GP |', '|---|---:|---:|---:|---:|']
    for year, values in by_year.items():
        a, b = values['model'], values['reference']
        lines.append(f"| {year} | {a['hits']} | {b['hits']} | {a['complete_podiums']} | {b['complete_podiums']} |")
    lines += ['', '## All races with a changed membership-hit count', '',
        'These are all positive and negative count differences, not a selection of favourable examples. Equal hit counts can still conceal different selected drivers. Full selections and all 48 GP are in `per_race.csv`.', '',
        '| Season / GP (raceId) | Model / reference hits | Missed by momentum | False positives from momentum |', '|---|---:|---|---|']
    for r in per_race:
        if r['hit_difference']:
            lines.append(f"| {r['year']} {r['race']} ({r['raceId']}) | {r['model_hits']} / {r['reference_hits']} | {r['missed_members'] or 'None'} | {r['false_positive_picks'] or 'None'} |")
    lines += ['', '## Lowest-hit GP', '',
        'All GP tied for the lowest observed momentum hit count are shown. This is a descriptive selection made after seeing the fixed test results, not a prespecified subgroup or evidence of its cause.', '']
    minimum = min(r['model_hits'] for r in per_race)
    for r in per_race:
        if r['model_hits'] == minimum:
            lines.append(f"- **{r['year']} {r['race']} ({r['raceId']}): {minimum}/3 hits.** Selected: {r['model_picks']}. Actual membership: {r['actual_members']}. Reference: {r['reference_hits']}/3.")
    lines += ['', '## Probability errors', '',
        'Membership picks use a relative ranking; a selected driver need not have probability above 0.5. Brier and log loss assess all driver probabilities, while hit counts assess only the three selected members. They can favour different models on a particular race or season. Independent driver probabilities need not sum to three.', '',
        'The following are the three highest-probability false positives and the three lowest-probability missed members. These are post-hoc examples, not proof of systematic bias. All 86 pick errors, including the reference probabilities and decisions, are retained in `membership_errors.csv`.', '',
        '| Season / GP | Driver | Error | Momentum probability | Reference probability | Reference selected |', '|---|---|---|---:|---:|---:|']
    examples = sorted((r for r in errors if r['error_type'] == 'false_positive'), key=lambda r: (-r['probability'], r['raceId'], r['driverId']))[:3]
    examples += sorted((r for r in errors if r['error_type'] == 'missed_podium'), key=lambda r: (r['probability'], r['raceId'], r['driverId']))[:3]
    for r in examples:
        lines.append(f"| {r['year']} {r['race']} | {r['driver']} | {r['error_type']} | {r['probability']:.4f} | {r['reference_probability']:.4f} | {r['reference_pick']} |")
    lines += ['', '## Interpretation and boundaries', '',
        'The advantage is two additional correct memberships across 48 GP, not two additional complete podiums; complete podiums increase by three. Seven GP improve, five worsen and 36 have equal hit counts. Both seasons contain 24 GP; the net membership gain occurs in 2024, while 2025 membership totals are equal. Probability scores and complete-membership counts provide additional, distinct comparisons.', '',
        'This small descriptive advantage does not establish statistical superiority or future accuracy. No confidence interval, significance test or formal calibration analysis is claimed. Only two test seasons are available and GP share drivers, teams and changing competitive conditions; treating 958 driver rows as independent trials would be misleading.', '',
        'Weather, tyre decisions, incidents, reliability, engine upgrades and team intent were not independently investigated for these errors. The outputs establish who was missed, not why. Momentum is observed recent performance, not a direct measurement of an engine change or a causal strategy effect. Source-policy limits, missing ranks, cold starts and selection exclusions remain applicable.', '',
        'Both models were fitted on the same 99 development GP before this consumed test. Earlier test-period results can supply already-published history for later GP without parameter refitting. No error described here permits retuning, outcome-driven exclusions or relabelling a new test. Experimental future forecasts are separate and have no demonstrated prospective accuracy.', '',
        'Sara’s Excel membership check is already complete and documented in `docs/manual_checks_sara.md`; older pending-check statements in immutable script70 outputs describe their creation time. This scripted review does not replace her work or establish a fresh autonomous analysis.', '']
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv('per_race.csv', per_race)
    write_csv('membership_errors.csv', errors)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (OUT / 'report.md').write_text('\n'.join(lines))
    require(before == {path: sha(path) for path in inputs}, 'Input changed during analysis')
    verified_inputs()
    outputs = ['per_race.csv', 'membership_errors.csv', 'summary.json', 'report.md']
    receipt = dict(executed_at_utc=datetime.now(timezone.utc).isoformat(),
        input_sha256=before, generator_sha256=sha('src/80_describe_fixed_test_errors.py'),
        output_sha256={name: hashlib.sha256((OUT / name).read_bytes()).hexdigest() for name in outputs},
        frozen_test_inputs_unchanged=True, original_test_manifest_entries_verified=len(freeze['source_sha256']))
    (OUT / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(dict(output=str(OUT), counts=counts, hit_distribution=own['hit_distribution'],
                          input_integrity=True), indent=2))


if __name__ == '__main__':
    main()
