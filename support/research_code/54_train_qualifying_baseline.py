"""Train the qualifying-only baseline on frozen v3; evaluate validation only.

Historical certification is not needed for a model with no historical features.
The immutable selection manifest still describes its original closure stage.
"""
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
import joblib
import pandas as pd
import sklearn
from sklearn.metrics import brier_score_loss, log_loss
from podium_model import FEATURES, features, make_model, top_three

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/qualifying_baseline_v3'


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def load_development_rows(path):
    """Reject test rows before converting/accessing any of their labels."""
    rows, ignored = [], 0
    with path.open() as f:
        for row in csv.DictReader(f):
            if row['split'] == 'test':
                ignored += 1
                continue
            if row['split'] not in {'train', 'validation'}:
                raise ValueError('Unexpected split')
            if row['input_audit_passed'] != '1' or row['target_verified'] != '1':
                raise ValueError('Unverified qualifying input/label')
            rows.append({**{k: row[k] for k in ['raceId','driverId','year','split','cutoff_local']},
                         'qualifying_position': float(row['qualifying_position']) if row['qualifying_position'] else float('nan'),
                         'qualifying_position_missing': int(row['qualifying_position_missing']),
                         'podium': int(row['podium'])})
    return pd.DataFrame(rows), ignored


def evaluate(pred):
    picked = top_three(pred)
    hits = pred.assign(hit=pred['podium']*picked).groupby('raceId')['hit'].sum()
    return dict(brier=float(brier_score_loss(pred['podium'], pred['probability'])),
                log_loss=float(log_loss(pred['podium'], pred['probability'], labels=[0,1])),
                mean_podium_hits_out_of_3=float(hits.mean()),
                exact_podium_membership_rate=float(hits.eq(3).mean()), races=len(hits), driver_rows=len(pred))


def validate_chronology(train, val):
    # ISO timestamps legitimately mix whole seconds and fractional seconds.
    # Parse each explicit ISO value without inferring one shared string format.
    train_dates = [datetime.fromisoformat(t) for t in train['cutoff_local']]
    val_dates = [datetime.fromisoformat(t) for t in val['cutoff_local']]
    if any(t.tzinfo is None for t in train_dates+val_dates):
        raise ValueError('Timezone-aware cutoffs required')
    if set(train['raceId']) & set(val['raceId']) or max(train_dates) >= min(val_dates):
        raise ValueError('Chronological split violated')


def main():
    freeze_path = 'data/freezes/2019_2025_qualifying_podium_v3.json'
    freeze = json.loads((ROOT/freeze_path).read_text())
    for path, digest in freeze['source_sha256'].items():
        if sha(path) != digest:
            raise ValueError('Frozen v3 source changed: '+path)
    frame, skipped = load_development_rows(ROOT/'data/derived/2019_2025_verified_core_v3.csv')
    if frame.duplicated(['raceId','driverId']).any():
        raise ValueError('Duplicate development row')
    if not frame.groupby('raceId')['split'].nunique().eq(1).all() or not frame.groupby('raceId')['podium'].sum().eq(3).all():
        raise ValueError('Race split or podium count invalid')
    train = frame[frame['split']=='train'].copy()
    val = frame[frame['split']=='validation'].copy()
    validate_chronology(train, val)
    model = make_model()
    model.fit(features(train), train['podium'])
    pred = val[['raceId','driverId','year','qualifying_position','qualifying_position_missing','podium']].copy()
    pred['probability'] = model.predict_proba(features(val))[:,1]
    pred['top3_pick'] = top_three(pred).astype(int)
    metrics = evaluate(pred)
    reference = pred.assign(probability=-pred['qualifying_position'])
    reference_picks = top_three(reference)
    reference_hits = reference.assign(hit=reference['podium']*reference_picks).groupby('raceId')['hit'].sum()
    summary = dict(generator='src/54_train_qualifying_baseline.py',
                   dataset_version=freeze['selection_version'], scope='qualifying-only baseline, validation evaluation',
                   train_rows=len(train), train_gp=train['raceId'].nunique(), validation_rows=len(val), validation_gp=val['raceId'].nunique(),
                   ignored_test_rows=skipped, test_labels_used=False, test_performance_evaluated=False,
                   historical_features_used=False, historical_dataset_certified=False,
                   features=FEATURES, seed=42, sklearn_version=sklearn.__version__,
                   fixed_hyperparameters=dict(C=1.0,max_iter=2000), metrics=metrics,
                   top3_qualifiers_reference=dict(mean_podium_hits_out_of_3=float(reference_hits.mean()),
                       exact_podium_membership_rate=float(reference_hits.eq(3).mean()),
                       identical_driver_picks=bool(pred['top3_pick'].astype(bool).eq(reference_picks).all())),
                   input_sha256={freeze_path:sha(freeze_path),
                       'data/derived/2019_2025_verified_core_v3.csv':sha('data/derived/2019_2025_verified_core_v3.csv')},
                   selection_or_split_modified=False)
    OUT.mkdir(exist_ok=True)
    (ROOT/'models').mkdir(exist_ok=True)
    joblib.dump(model, ROOT/'models/qualifying_baseline_v3.joblib')
    summary['model_artifact'] = 'models/qualifying_baseline_v3.joblib'
    summary['model_sha256'] = sha(summary['model_artifact'])
    summary['code_sha256'] = {p:sha(p) for p in ['src/54_train_qualifying_baseline.py','src/podium_model.py']}
    pred.to_csv(OUT/'validation_predictions.csv', index=False)
    summary['validation_prediction_sha256'] = sha('results/qualifying_baseline_v3/validation_predictions.csv')
    pred.assign(hit=pred['podium']*pred['top3_pick']).groupby('raceId').agg(podium_hits=('hit','sum'),driver_rows=('driverId','size')).to_csv(OUT/'validation_by_race.csv')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    report = [
        '# Qualifying-only baseline on frozen v3', '',
        'Generator: src/54_train_qualifying_baseline.py. This fixed-specification reference can be trained while the separate historical audit remains incomplete, because it uses no prior-race results.', '',
        f"Train: {summary['train_gp']} GP / {len(train)} rows (2019–2021). Validation: {summary['validation_gp']} GP / {len(val)} rows (2022–2023). The existing split is unchanged. Test rows are skipped before label conversion; no test prediction or performance is produced.", '',
        'Inputs: qualifying position and its missingness indicator. Median imputation and scaling are fitted on training only. No driver/team ID, publication metadata, result, grid or quality flag is used as a model feature.', '',
        f"Validation mean podium members identified: {metrics['mean_podium_hits_out_of_3']:.3f} / 3. Exact three-member podium: {metrics['exact_podium_membership_rate']:.1%}. Brier: {metrics['brier']:.4f}; log loss: {metrics['log_loss']:.4f}.", '',
        f"Reference picking the first three qualifiers: {reference_hits.mean():.3f} / 3. Ties use numeric driver ID for reproducibility; it is not a learned input.", '',
        'This predicts podium membership, not the exact finishing order. Independent driver probabilities need not sum to three. Validation is development evidence, not final-test accuracy. Selection is limited and training relatively small; races share drivers/teams and are not independent samples. This establishes the reference to compare against momentum later, without changing source admission based on performance.', '',
        'Artifacts: models/qualifying_baseline_v3.joblib, validation_predictions.csv, validation_by_race.csv and summary.json. The historical freeze flags remain false until that separate work is finished.',
    ]
    (OUT/'report.md').write_text('\n'.join(report)+'\n')
    print(json.dumps(summary,indent=2))
    print('Core -> development filtering:', len(frame)+skipped, '->', len(frame), '; skipped test rows:', skipped)
    print('Train/validation rows:',len(train),len(val),'; no join or silent driver drops.')


if __name__ == '__main__':
    main()
