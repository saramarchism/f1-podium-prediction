"""Rebuild all frozen features and independently recalculate saved test metrics."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from delivery_integrity import ROOT, verify_delivery, load_delivery
from momentum import build_momentum


def read(path):
    with (ROOT / path).open(newline='') as stream:
        return list(csv.DictReader(stream))


def metrics(rows, pick='top3_pick', target='podium', race='raceId'):
    keys = [(r[race], r.get('driverId', r.get('driver_id'))) for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError('Duplicate scoring keys')
    groups = defaultdict(list)
    for r in rows:
        if r[pick] not in ('0', '1') or r[target] not in ('0', '1'):
            raise ValueError('Invalid scoring indicator')
        groups[r[race]].append(r)
    hits = []
    for group in groups.values():
        if sum(int(r[pick]) for r in group) != 3 or sum(int(r[target]) for r in group) != 3:
            raise ValueError('Three predicted and actual members required')
        hits.append(sum(int(r[pick]) * int(r[target]) for r in group))
    p = [float(r['probability']) for r in rows]
    if not all(math.isfinite(x) and 0 <= x <= 1 for x in p):
        raise ValueError('Invalid probability')
    result = dict(races=len(groups), driver_rows=len(rows), hits=sum(hits), complete_gp=hits.count(3),
                  mean_hits=sum(hits) / len(hits), complete_share=hits.count(3) / len(hits))
    result['brier'] = math.fsum((x - int(r[target])) ** 2 for x, r in zip(p, rows)) / len(rows)
    eps = 2.220446049250313e-16
    result['log_loss'] = math.fsum(-math.log(min(1 - eps, max(eps, x))) if int(r[target]) else
        -math.log1p(-min(1 - eps, max(eps, x))) for x, r in zip(p, rows)) / len(rows)
    return result


def main():
    profile = verify_delivery()
    inputs, calendar, versions = load_delivery(profile)
    rebuilt = build_momentum(inputs, calendar, versions)
    cached = {(r['raceId'], r['driverId']): r for r in read(profile['feature_csv'])}
    model = json.loads((ROOT / 'data/freezes/2019_2025_final_model_v2.json').read_text())
    if len(rebuilt) != len(inputs) or len(cached) != len(inputs):
        raise ValueError('Feature population mismatch')
    values_checked = 0
    for source, generated in zip(inputs, rebuilt):
        row = {**source, **generated}; expected = cached[row['raceId'], row['driverId']]
        for col in model['features']:
            a, b = row[col], expected[col]
            if a in ('', None) and b == '':
                pass
            elif a in ('', None) or b == '' or abs(float(a) - float(b)) > 1e-12:
                raise ValueError('Frozen feature differs: ' + col)
            values_checked += 1
    predictions = read('results/final_test_v2/driver_error_details.csv')
    reference = read('results/final_test_v2/reference_predictions.csv')
    own, ref = metrics(predictions), metrics(reference)
    original = json.loads((ROOT / 'results/final_test_v2/summary.json').read_text())
    for calc, label in [(own, 'model_metrics'), (ref, 'reference_metrics')]:
        for key, stored in [('mean_hits', 'mean_podium_hits_out_of_3'), ('complete_share', 'exact_podium_membership_rate'),
                            ('brier', 'brier'), ('log_loss', 'log_loss')]:
            if not math.isclose(calc[key], original[label][stored], rel_tol=0, abs_tol=1e-12):
                raise ValueError('Saved metric mismatch: ' + key)
    comparison = None
    auto_file = ROOT / 'data/process_comparison/autonomous_run_2026_12_02/outputs/test_driver_probabilities.csv'
    if auto_file.exists():
        auto_rows = read(str(auto_file.relative_to(ROOT)))
        auto = metrics(auto_rows, 'model_selected', 'actual', 'race_id')
        ids = {r['race_id'] for r in auto_rows}
        shared = metrics([r for r in predictions if r['raceId'] in ids])
        if auto['hits'] != 16 or shared['hits'] != 18:
            raise ValueError('Preserved autonomous comparison differs')
        comparison = dict(common_gp=len(ids), guided_hits=shared['hits'], autonomous_hits=auto['hits'],
                          matched_candidate_pools=False, note='Spain2025 Stroll roster difference is retained and documented.')
    result = dict(profile=profile['profile'], numerical_integrity='passed', native_documents_rechecked=False,
        input_rows=len(inputs), feature_values_checked=values_checked, history_gp=len(versions),
        history_rows=sum(len(v.rows) for v in versions), model=own, reference=ref, autonomous=comparison,
        model_fitting_performed=False, test_used_for_selection=False, prediction_inference_performed=False)
    verify_delivery()
    out = ROOT / 'results/delivery_verification'; out.mkdir(parents=True, exist_ok=True)
    (out / 'numerical_check.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
