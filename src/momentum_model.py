"""Fixed feature groups and train-only preprocessing for the momentum comparison."""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from podium_model import FEATURES as QUALIFYING, features as qualifying_features

DRIVER = ['driver_recent_mean_classified_finish', 'driver_recent_podium_rate',
          'driver_recent_unclassified_rate', 'driver_history_count', 'driver_classified_history_count']
TEAM = ['team_recent_mean_classified_finish', 'team_recent_podium_rate',
        'team_recent_unclassified_rate', 'team_history_gp_count', 'team_recent_classified_gp_count',
        'team_recent_entry_count', 'team_season_podium_rate', 'team_season_gp_count']
VARIANTS = {'qualifying': QUALIFYING, 'qualifying_driver': QUALIFYING+DRIVER,
            'qualifying_team': QUALIFYING+TEAM, 'qualifying_driver_team': QUALIFYING+DRIVER+TEAM}


def features(frame, variant):
    columns = VARIANTS[variant]
    qualifying_features(frame)  # Also check the original missing-rank contract.
    out = frame.loc[:, columns].apply(pd.to_numeric, errors='raise').copy()
    for col in columns:
        vals = out[col].dropna()
        if not ((vals >= 0) & (vals < float('inf'))).all():
            raise ValueError('Invalid momentum feature: ' + col)
        if col.endswith('_rate') and not vals.le(1).all():
            raise ValueError('Invalid rate: ' + col)
        if 'count' in col and not (vals % 1 == 0).all():
            raise ValueError('Non-integer history count: ' + col)
    return out


def make_model(variant):
    columns = VARIANTS[variant]
    numeric = Pipeline([('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
                        ('scale', StandardScaler())])
    return Pipeline([('features', ColumnTransformer([('numeric', numeric, columns)], remainder='drop')),
        ('model', LogisticRegression(C=1.0, max_iter=2000, random_state=42))])
