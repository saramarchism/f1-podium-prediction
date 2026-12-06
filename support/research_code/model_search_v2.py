"""Bounded temporal model search. No test-label loading or implicit random split."""
import importlib.util
import json
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from momentum_model import features
from podium_model import top_three
from verified_momentum import ROOT, verify_freeze

SPEC = 'data/model_spec_momentum_v2.json'
FEATURE_FREEZE = 'data/freezes/2019_2025_momentum_features_v1.json'
V1_FREEZE = 'data/freezes/2019_2025_model_selection_v1.json'
FINAL_FREEZE = 'data/freezes/2019_2025_final_model_v2.json'

spec = importlib.util.spec_from_file_location('comparison_v1', ROOT/'src/67_compare_momentum_models.py')
comparison = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comparison)
baseline = comparison.baseline


def load_development():
    manifest = verify_freeze(FEATURE_FREEZE)
    verify_freeze(V1_FREEZE)
    labels, ignored = baseline.load_development_rows(ROOT/'data/derived/2019_2025_verified_core_v3.csv')
    predictors = comparison.load_development_features(ROOT/manifest['feature_csv'])
    frame = predictors.merge(labels[['raceId','driverId','podium']],on=['raceId','driverId'],
        validate='one_to_one',how='outer',indicator=True)
    if len(frame)!=len(labels) or not frame['_merge'].eq('both').all():
        raise ValueError('Development join population mismatch')
    print(f'Development features/labels: {len(predictors)} + {len(labels)} -> {len(frame)}; zero drops; {ignored} test rows skipped.')
    frame = frame.drop(columns='_merge')
    columns = comparison.VARIANTS['qualifying_driver_team']
    frame[columns] = frame[columns].replace('',float('nan')).apply(pd.to_numeric,errors='raise')
    frame['year'] = pd.to_numeric(frame['year'],errors='raise')
    if not frame.groupby('raceId')['split'].nunique().eq(1).all() or not frame.groupby('raceId')['podium'].sum().eq(3).all():
        raise ValueError('Race split/label mismatch')
    return frame, ignored


def make_model(candidate, settings):
    if candidate['family']=='logistic':
        return Pipeline([('impute',SimpleImputer(strategy='median',keep_empty_features=True)),
            ('scale',StandardScaler()),('model',LogisticRegression(C=candidate['C'],max_iter=2000,
                random_state=settings['seed']))])
    if candidate['family']=='hist_gradient_boosting':
        # Native missing-value treatment; early_stopping=False prevents an
        # implicit random validation subset. No class balancing/calibration.
        return HistGradientBoostingClassifier(max_leaf_nodes=candidate['max_leaf_nodes'],
            min_samples_leaf=candidate['min_samples_leaf'],random_state=settings['seed'],
            **settings['hist_fixed'])
    raise ValueError('Unknown model family')


def chronological_fold(frame, definition):
    if not frame['split'].eq('train').all():
        raise ValueError('Internal folds must contain only original training rows')
    train = frame[frame['year'].isin(definition['train_years'])].copy()
    score = frame[frame['year'].isin(definition['score_years'])].copy()
    if train.empty or score.empty:
        raise ValueError('Empty internal temporal fold')
    baseline.validate_chronology(train,score)
    if set(train['raceId']) & set(score['raceId']):
        raise ValueError('GP appears in both fold partitions')
    return train,score


def predict(model,frame):
    result = frame[['raceId','driverId','year','podium']].copy()
    result['probability'] = model.predict_proba(features(frame,'qualifying_driver_team'))[:,1]
    result['top3_pick'] = top_three(result).astype(int)
    return result


def choose_candidate(rows, candidate_order):
    return min(rows,key=lambda r:(-r['mean_podium_hits_out_of_3'],r['brier'],candidate_order.index(r['id'])))


def passes_validation_gate(challenger, incumbent):
    return (challenger['mean_podium_hits_out_of_3'] > incumbent['mean_podium_hits_out_of_3'] or
        (challenger['mean_podium_hits_out_of_3'] == incumbent['mean_podium_hits_out_of_3'] and
         challenger['brier'] < incumbent['brier']))
