"""Read-only numerical review of two preserved runs, with no fitting or collection."""
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTO = ROOT / 'data/process_comparison/autonomous_run_2026_12_02'
OUT = ROOT / 'results/guided_autonomous_comparison_v1'


def load(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table(path, autonomous=False, reference=False):
    output = {}
    for r in rows(path):
        key = (int(r['race_id' if autonomous else 'raceId']), int(r['driver_id' if autonomous else 'driverId']))
        require(key not in output, f'Duplicate row: {key}')
        y = int(r['actual' if autonomous else 'podium'])
        pick = int(r[('reference_selected' if reference else 'model_selected') if autonomous else 'top3_pick'])
        p = None if autonomous and reference else float(r['probability'])
        require(y in (0, 1) and pick in (0, 1), f'Invalid binary input: {key}')
        require(p is None or math.isfinite(p) and 0 <= p <= 1, f'Invalid probability: {key}')
        output[key] = dict(y=y, pick=pick, p=p)
    return output


def measures(data):
    grouped = defaultdict(list)
    for (rid, _), record in data.items():
        grouped[rid].append(record)
    hits = []
    for rid, group in grouped.items():
        require(sum(r['y'] for r in group) == 3, f'Incomplete targets: {rid}')
        require(sum(r['pick'] for r in group) == 3, f'Incomplete selections: {rid}')
        hits.append(sum(r['y'] * r['pick'] for r in group))
    result = dict(races=len(grouped), driver_rows=len(data), hits=sum(hits), mean_hits=sum(hits) / len(hits),
                  complete_gp=hits.count(3), complete_share=hits.count(3) / len(hits))
    if all(r['p'] is not None for r in data.values()):
        result['brier'] = math.fsum((r['p'] - r['y']) ** 2 for r in data.values()) / len(data)
        result['log_loss'] = math.fsum(-math.log(min(1 - 1e-15, max(1e-15, r['p']))) if r['y'] else
            -math.log1p(-min(1 - 1e-15, max(1e-15, r['p']))) for r in data.values()) / len(data)
    return result


def main():
    snapshot = load(OUT / 'snapshot_receipt.json')
    for file, value in snapshot['files_sha256'].items():
        require(digest(AUTO / file) == value, f'Changed snapshot: {file}')
    inventory = []
    for line in (AUTO / 'reports/artifact_hashes.sha256').read_text().splitlines():
        value, file = line.split('  ', 1)
        require(digest(AUTO / file) == value, f'Autonomous inventory mismatch: {file}')
        inventory.append(file)
    original_manifest = load(ROOT / 'results/data_manifest.json')
    for item in original_manifest:
        require(digest(AUTO / item['file']) == item['sha256'] == digest(ROOT / item['file']), 'Raw inputs differ')
    require(digest(AUTO / 'AUTONOMOUS_TASK.md') == digest(ROOT / 'handoff/autonomous_analysis/AUTONOMOUS_TASK.md'),
            'Autonomous task differs from the prepared handoff')
    for file in ['data/freezes/2019_2025_final_test_v2.json', 'data/freezes/2019_2025_momentum_features_v1.json']:
        for path, value in load(ROOT / file)['source_sha256'].items():
            require(digest(ROOT / path) == value, f'Guided freeze mismatch: {path}')
    guided = table(ROOT / 'results/final_test_v2/driver_error_details.csv')
    guided_reference = table(ROOT / 'results/final_test_v2/reference_predictions.csv')
    auto = table(AUTO / 'outputs/test_driver_probabilities.csv', autonomous=True)
    auto_reference = table(AUTO / 'outputs/test_driver_probabilities.csv', autonomous=True, reference=True)
    auto_metrics = measures(auto)
    auto_ref_metrics = measures(auto_reference)
    stored = load(AUTO / 'outputs/test_metrics.json')
    require(auto_metrics['hits'] == stored['model']['total_hits'] and auto_metrics['complete_gp'] == stored['model']['perfect_races'], 'Autonomous membership mismatch')
    require(auto_ref_metrics['hits'] == stored['reference']['total_hits'] and auto_ref_metrics['complete_gp'] == stored['reference']['perfect_races'], 'Autonomous reference mismatch')
    for field in ['brier', 'log_loss']:
        require(math.isclose(auto_metrics[field], stored[field], abs_tol=1e-12, rel_tol=0), f'Autonomous metric mismatch: {field}')
    auto_races = {rid for rid, _ in auto}
    require(auto_races <= {rid for rid, _ in guided}, 'Autonomous test includes a non-guided GP')
    shared = auto.keys() & guided.keys()
    extras = dict(autonomous_only=sorted(auto.keys() - guided.keys()), guided_only_on_common_races=sorted(k for k in guided if k[0] in auto_races and k not in auto))
    require(all(auto[k]['y'] == guided[k]['y'] for k in shared), 'Shared targets differ')
    methods = dict(guided={k: v for k, v in guided.items() if k[0] in auto_races},
                   guided_reference={k: v for k, v in guided_reference.items() if k[0] in auto_races},
                   autonomous=auto, autonomous_top3_reference=auto_reference)
    own_populations = {name: measures(data) for name, data in methods.items()}
    same_population = {name: measures({k: v for k, v in data.items() if k in shared}) for name, data in methods.items()}
    events = {int(e['race_id']): e for e in load(AUTO / 'evidence/event_facts.json')}
    history = load(AUTO / 'evidence/history.json')
    model = load(AUTO / 'outputs/model_frozen.json')
    traces, max_error = [], 0.0
    cutoff_differences = {}
    guided_features = {(int(r['raceId']), int(r['driverId'])): r for r in rows(ROOT / 'data/derived/2019_2025_momentum_features_v1.csv')}
    for raw in rows(AUTO / 'outputs/test_driver_probabilities.csv'):
        rid, did = int(raw['race_id']), raw['driver_id']
        event = events[rid]
        cutoff = datetime.fromisoformat(event['cutoff'])
        available = [h for h in history if h['race_date'] < event['race_date'] and datetime.fromisoformat(h['available_at']) < cutoff]
        recent = sorted((h for h in available if did in h['participants']), key=lambda h: h['race_date'])[-5:]
        season = [h for h in available if h['year'] == event['year']]
        rank = int(raw['qualifying_rank']) if raw['qualifying_rank'] else None
        values = [1 / math.sqrt(rank) if rank is not None else 0.0, float(rank is not None),
            (sum(did in h['podium'] for h in recent) + 1) / (len(recent) + 6), len(recent) / 5,
            (sum(h['podium_teams'].count(raw['constructor_id']) for h in season) + 1) / (2 * len(season) + 6), len(season) / 25]
        fitted = model['selected']
        logit = fitted['intercept'] + sum(w * (values[c] - mean) / scale for c, mean, scale, w in
            zip(fitted['columns'], fitted['mean'], fitted['scale'], fitted['coefficients']))
        probability = 1 / (1 + math.exp(-logit))
        max_error = max(max_error, abs(probability - float(raw['probability'])))
        key = (rid, int(did))
        if key in guided_features:
            require(guided_features[key]['qualifying_position'] == raw['qualifying_rank'], f'Qualifying difference: {key}')
            if datetime.fromisoformat(guided_features[key]['cutoff_local']) != cutoff:
                cutoff_differences[str(rid)] = dict(guided=guided_features[key]['cutoff_local'], autonomous=event['cutoff'])
        traces.append(dict(raceId=rid, driverId=did, prior_driver_races=[h['race_id'] for h in recent],
            prior_driver_dates=[h['race_date'] for h in recent], team_season_races=[h['race_id'] for h in season],
            observed_team_season_gp=len(season), elapsed_calendar_rounds=event['round'] - 1))
    require(max_error < 1e-12, 'Frozen autonomous probabilities do not reconstruct')
    per_race = []
    for rid in sorted(auto_races):
        record = dict(raceId=rid, year=events[rid]['year'], race=events[rid]['race'])
        for name, data in methods.items():
            group = {k: v for k, v in data.items() if k[0] == rid}
            record[name + '_hits'] = measures(group)['hits']
            record[name + '_picks'] = '|'.join(str(k[1]) for k, v in sorted(group.items()) if v['pick'])
        original = next(r for r in rows(AUTO / 'outputs/test_predictions.csv') if int(r['race_id']) == rid)
        require(record['autonomous_hits'] == int(original['model_hits']) and record['autonomous_top3_reference_hits'] == int(original['reference_hits']), 'Autonomous per-race mismatch')
        record['guided_minus_autonomous_hits'] = record['guided_hits'] - record['autonomous_hits']
        per_race.append(record)
    coverage = {label: sum(not e['exclusions'] and e['split'] == label for e in events.values()) for label in ['train', 'validation', 'test']}
    summary = dict(analysis='post-hoc comparison of preserved, differently developed workflows',
        same_original_csv_files=7, unchanged_task_prompt=True, autonomous_inventory_entries_verified=len(inventory),
        autonomous_coverage_gp=coverage, autonomous_history_snapshots=len(history),
        guided_full_test=measures(guided), autonomous_full_test=auto_metrics,
        common_races=len(auto_races), common_driver_rows=len(shared), roster_differences=extras,
        common_races_own_populations=own_populations, common_driver_population=same_population,
        shared_labels_and_qualifying_ranks_match=True, cutoff_differences=cutoff_differences,
        autonomous_probability_max_reconstruction_error=max_error,
        guided_vs_autonomous_gp=dict(improved=sum(r['guided_minus_autonomous_hits'] > 0 for r in per_race),
            worsened=sum(r['guided_minus_autonomous_hits'] < 0 for r in per_race), unchanged=sum(r['guided_minus_autonomous_hits'] == 0 for r in per_race)),
        new_training=False, new_test_selection=False, new_source_collection=False,
        controlled_causal_experiment=False, clean_environment_installation_performed=False,
        independent_chat_transcript_available=False)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    (OUT / 'autonomous_history_traces.json').write_text(json.dumps(traces, indent=2) + '\n')
    with (OUT / 'common_race_comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(per_race[0]))
        writer.writeheader(); writer.writerows(per_race)
    (OUT / 'calculation_receipt.json').write_text(json.dumps(dict(generator='src/81_compare_guided_autonomous.py',
        generator_sha256=digest(Path(__file__)), snapshot_receipt_sha256=digest(OUT / 'snapshot_receipt.json'),
        guided_test_freeze_sha256=digest(ROOT / 'data/freezes/2019_2025_final_test_v2.json'),
        output_sha256={f: digest(OUT / f) for f in ['summary.json','autonomous_history_traces.json','common_race_comparison.csv']}), indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
