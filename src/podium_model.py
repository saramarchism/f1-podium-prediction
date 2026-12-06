"""Qualifying-only predictor with an explicit feature allowlist."""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ['qualifying_position', 'qualifying_position_missing']


def features(frame):
    out = frame.loc[:, FEATURES].copy()
    out['qualifying_position'] = pd.to_numeric(out['qualifying_position'], errors='raise')
    out['qualifying_position_missing'] = pd.to_numeric(out['qualifying_position_missing'], errors='raise')
    if not out['qualifying_position_missing'].isin([0, 1]).all():
        raise ValueError('Missingness flag must be binary')
    if not out['qualifying_position'].isna().eq(out['qualifying_position_missing'].eq(1)).all():
        raise ValueError('Qualifying position and missingness disagree')
    present = out['qualifying_position'].dropna()
    if not ((present >= 1) & (present <= 30) & (present % 1 == 0)).all():
        raise ValueError('Invalid qualifying rank')
    return out


def make_model():
    numeric = Pipeline([('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
                        ('scale', StandardScaler())])
    return Pipeline([('features', ColumnTransformer([('numeric', numeric, FEATURES)], remainder='drop')),
                     ('model', LogisticRegression(C=1.0, max_iter=2000, random_state=42))])


def top_three(frame, score='probability'):
    """Deterministic membership picks; ranking is not a predicted finish order."""
    if frame.duplicated(['raceId', 'driverId']).any():
        raise ValueError('Duplicate driver/race rows')
    if frame.groupby('raceId').size().lt(3).any():
        raise ValueError('At least three entrants required per race')
    work = frame.assign(_driver_key=pd.to_numeric(frame['driverId'], errors='raise'))
    ordered = work.sort_values(['raceId', score, '_driver_key'], ascending=[True, False, True], na_position='last')
    picked = ordered.groupby('raceId', sort=False).head(3).index
    return pd.Series(frame.index.isin(picked), index=frame.index)
