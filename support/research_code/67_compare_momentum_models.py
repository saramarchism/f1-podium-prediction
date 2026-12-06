"""Fixed four-way comparison on validation; select and freeze before any test scoring."""
import csv
import importlib.util
import json
import joblib
import pandas as pd
import sklearn

from momentum_model import VARIANTS, features, make_model
from podium_model import top_three
from verified_momentum import ROOT, sha, verify_freeze

OUT = ROOT/'results/momentum_comparison_v1'
FREEZE = ROOT/'data/freezes/2019_2025_model_selection_v1.json'
SPEC = 'data/model_spec_momentum_v1.json'
FEATURE_FREEZE = 'data/freezes/2019_2025_momentum_features_v1.json'

spec = importlib.util.spec_from_file_location('reference_baseline', ROOT/'src/54_train_qualifying_baseline.py')
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


def load_development_features(path):
    """Filter test predictors before joining to the development-only labels."""
    with path.open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['split'] in {'train','validation'}]
    frame = pd.DataFrame(rows)
    if not frame['momentum_verified'].eq('1').all():
        raise ValueError('Unverified momentum')
    return frame


def main():
    if FREEZE.exists():
        verify_freeze(str(FREEZE.relative_to(ROOT)))
        print('Model selection v1 hashes verified; no overwrite or test evaluation.')
        return
    manifest = verify_freeze(FEATURE_FREEZE)
    settings = json.loads((ROOT/SPEC).read_text())
    if settings['variants'] != list(VARIANTS) or (settings['C'],settings['random_state'],settings['max_iter']) != (1.0,42,2000):
        raise ValueError('Specification differs from fixed implementation')
    label_frame, skipped = baseline.load_development_rows(ROOT/'data/derived/2019_2025_verified_core_v3.csv')
    feature_frame = load_development_features(ROOT/manifest['feature_csv'])
    # Keep one copy of source fields; only labels are joined from the core.
    if feature_frame.duplicated(['raceId','driverId']).any():
        raise ValueError('Duplicate feature key')
    frame = feature_frame.merge(label_frame[['raceId','driverId','podium']],
        on=['raceId','driverId'], how='outer', validate='one_to_one', indicator=True)
    if len(frame) != len(label_frame) or not frame['_merge'].eq('both').all():
        raise ValueError('Feature/label join changed development population')
    print(f'Development feature/label one-to-one join: {len(feature_frame)} + {len(label_frame)} -> {len(frame)}; zero drops; {skipped} test rows skipped.')
    frame = frame.drop(columns='_merge')
    # CSV blanks represent legitimate missing means, never fabricated zero ranks.
    numeric = list(dict.fromkeys(c for cols in VARIANTS.values() for c in cols))
    frame[numeric] = frame[numeric].replace('', float('nan')).apply(pd.to_numeric, errors='raise')
    train, val = frame[frame['split']=='train'].copy(), frame[frame['split']=='validation'].copy()
    baseline.validate_chronology(train,val)
    if not frame.groupby('raceId')['split'].nunique().eq(1).all() or not frame.groupby('raceId')['podium'].sum().eq(3).all():
        raise ValueError('Invalid split or target population')
    OUT.mkdir(exist_ok=True)
    rows, artifacts = [], []
    for variant in VARIANTS:
        model = make_model(variant)
        model.fit(features(train,variant), train['podium'])
        pred = val[['raceId','driverId','year','podium']].copy()
        pred['probability'] = model.predict_proba(features(val,variant))[:,1]
        pred['top3_pick'] = top_three(pred).astype(int)
        if variant == 'qualifying':
            previous = pd.read_csv(ROOT/'results/qualifying_baseline_v3/validation_predictions.csv', dtype={'raceId':str,'driverId':str})
            joined = pred.merge(previous[['raceId','driverId','probability']],on=['raceId','driverId'],validate='one_to_one',suffixes=('','_old'))
            if len(joined)!=len(pred) or not (abs(joined['probability']-joined['probability_old']) < 1e-12).all():
                raise ValueError('Qualifying reference is not reproducible')
        pred_file = f'results/momentum_comparison_v1/{variant}_validation_predictions.csv'
        pred.to_csv(ROOT/pred_file,index=False)
        model_file = f'models/{variant}_momentum_v1.joblib'
        joblib.dump(model,ROOT/model_file)
        artifacts.extend([pred_file,model_file])
        metrics = baseline.evaluate(pred)
        rows.append(dict(variant=variant, features=VARIANTS[variant], model_artifact=model_file, **metrics))
    selected = min(rows, key=lambda r:(-r['mean_podium_hits_out_of_3'],r['brier'],list(VARIANTS).index(r['variant'])))
    reference = rows[0]
    selected_pred = pd.read_csv(ROOT/f"results/momentum_comparison_v1/{selected['variant']}_validation_predictions.csv",dtype={'raceId':str,'driverId':str})
    by_race = selected_pred.assign(hit=selected_pred['podium']*selected_pred['top3_pick'],
        false_positive=(1-selected_pred['podium'])*selected_pred['top3_pick'],
        false_negative=selected_pred['podium']*(1-selected_pred['top3_pick'])).groupby('raceId').agg(
        podium_hits=('hit','sum'),false_positives=('false_positive','sum'),missed_podium_drivers=('false_negative','sum'))
    by_race.to_csv(OUT/'selected_validation_by_race.csv')
    summary = dict(generator='src/67_compare_momentum_models.py', feature_version='momentum_v1',
        spec_file=SPEC, comparison=rows, selected_variant=selected['variant'],
        selection_rule=settings['selection_rule'], seed=42, sklearn_version=sklearn.__version__,
        train_rows=len(train), validation_rows=len(val), ignored_test_rows=skipped,
        train_gp=train['raceId'].nunique(),validation_gp=val['raceId'].nunique(),
        test_labels_used=False,test_predictions_generated=False,test_performance_evaluated=False,
        hyperparameter_search=False, qualifying_reference_reproduced=True,
        selected_validation_error_counts=dict(hits=int(by_race['podium_hits'].sum()),
            false_positives=int(by_race['false_positives'].sum()),missed_podium_drivers=int(by_race['missed_podium_drivers'].sum())),
        selected_validation_hits_distribution={str(k):int(v) for k,v in by_race['podium_hits'].value_counts().sort_index().items()},
        selection_or_split_modified=False, refit_on_validation=False)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    report = ['# Qualifying and momentum: validation comparison', '', 'Generator: src/67_compare_momentum_models.py.', '',
        f"Train: {summary['train_gp']} GP / {len(train)} rows. Validation: {summary['validation_gp']} GP / {len(val)} rows. Final test: skipped, no performance inspected.", '',
        'Four fixed logistic regressions, C=1, seed=42, train-only median imputation and scaling. No driver/team ID, grid, same-race result, weather, strategy or publication metadata enters the estimator. Features and selection rule were written before this run in data/model_spec_momentum_v1.json. No hyperparameter search.', '',
        '| Inputs | Mean podium hits / 3 | Exact membership | Brier | Log loss |',
        '|---|---:|---:|---:|---:|']
    for r in rows:
        report.append(f"| {r['variant']} | {r['mean_podium_hits_out_of_3']:.3f} | {r['exact_podium_membership_rate']:.1%} | {r['brier']:.4f} | {r['log_loss']:.4f} |")
    report += ['',f"Selected by the declared rule: **{selected['variant']}**. Mean membership hits difference from qualifying only: {selected['mean_podium_hits_out_of_3']-reference['mean_podium_hits_out_of_3']:+.3f} per GP.", '',
        'The first row reproduces the saved qualifying baseline probabilities within 1e-12. Each model picks three unique drivers per GP; this is membership, not exact finishing order. Driver probabilities are independently estimated and need not sum to three.', '',
        f"Selected-model validation errors: {summary['selected_validation_error_counts']}. Detailed predictions and per-GP errors are alongside this report. These are sports-prediction errors; their causes have not been independently established. They do not justify changing source admission.", '',
        'Validation is used to choose among these four variants, so it is optimistic as an accuracy estimate of the selected model. GP share teams/drivers; rows are not independent. Source limitations and cold starts from the feature report remain. The limited historical window and changes in team performance constrain generalisation. Momentum is an association with past results, not a measured engine or strategy effect.', '',
        'Model selection, code, feature freeze, artifacts and validation outputs are pinned in data/freezes/2019_2025_model_selection_v1.json before final-test use. The selected model is retained with its training-only fit; no validation or test refit. Human metric recomputation and the personal reflection remain pending.']
    (OUT/'report.md').write_text('\n'.join(report)+'\n')
    files = [SPEC,FEATURE_FREEZE,'src/67_compare_momentum_models.py','src/momentum_model.py',
        'src/podium_model.py','src/54_train_qualifying_baseline.py',
        'data/derived/2019_2025_verified_core_v3.csv',
        'results/qualifying_baseline_v3/validation_predictions.csv',*artifacts,
        'results/momentum_comparison_v1/summary.json','results/momentum_comparison_v1/report.md',
        'results/momentum_comparison_v1/selected_validation_by_race.csv']
    freeze = dict(model_selection_version='momentum_model_selection_v1',selected_variant=selected['variant'],
        model_artifact=selected['model_artifact'],features=selected['features'],spec_file=SPEC,
        test_performance_evaluated=False,source_sha256={file:sha(file) for file in files})
    FREEZE.write_text(json.dumps(freeze,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
