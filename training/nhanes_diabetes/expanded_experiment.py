"""Exploratory nested CV, development training partition only; no external test."""
import json
from pathlib import Path

import numpy as np
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.calibration import CalibratedClassifierCV
from train import DEVELOPMENT, FEATURES, SEED, _read, build_cohort


def main():
    cohort = build_cohort(DEVELOPMENT)
    activity = _read(DEVELOPMENT, 'PAQ')[['SEQN', 'PAD680']].copy()
    activity['PAD680'] = activity.PAD680.where(activity.PAD680.between(0, 1440))
    cohort = cohort.merge(activity, on='SEQN', how='left', validate='one_to_one')
    x = cohort[FEATURES + ['PAD680']]
    y = cohort.target
    x, _, y, _ = train_test_split(x, y, test_size=.30, stratify=y, random_state=SEED)
    outer = StratifiedKFold(4, shuffle=True, random_state=SEED)
    inner = StratifiedKFold(3, shuffle=True, random_state=SEED + 1)
    results = {}
    for feature_set in ('base', 'with_sedentary'):
        xx = x[FEATURES] if feature_set == 'base' else x
        for method in ('median', 'knn'):
            for algorithm in ('logistic', 'forest'):
                imputer = SimpleImputer(strategy='median') if method == 'median' else KNNImputer(n_neighbors=5)
                estimator = LogisticRegression(max_iter=2000, random_state=SEED) if algorithm == 'logistic' else RandomForestClassifier(n_estimators=150, n_jobs=1, random_state=SEED)
                pipe = Pipeline([('imputer', imputer), ('scale', StandardScaler()), ('model', estimator)])
                grid = {'model__C': [.03, .3, 3], 'model__class_weight': [None, 'balanced']} if algorithm == 'logistic' else {'model__max_depth': [3, 5], 'model__min_samples_leaf': [5, 15], 'model__class_weight': [None, 'balanced']}
                search = GridSearchCV(pipe, grid, scoring='roc_auc', cv=inner, n_jobs=1)
                scores = cross_val_predict(search, xx, y, cv=outer, method='predict_proba', n_jobs=1)[:, 1]
                results[f'{feature_set}_{method}_{algorithm}'] = {'roc_auc': float(roc_auc_score(y, scores)), 'average_precision': float(average_precision_score(y, scores)), 'brier_score': float(brier_score_loss(y, scores))}
                print(feature_set, method, algorithm, results[f'{feature_set}_{method}_{algorithm}'], flush=True)
    # Separate cross-fitted comparison; calibration is evaluated in outer folds.
    base = Pipeline([('imputer', SimpleImputer()), ('scale', StandardScaler()), ('model', LogisticRegression(C=.1, class_weight='balanced', max_iter=2000, random_state=SEED))])
    calibrated = CalibratedClassifierCV(base, method='sigmoid', cv=inner)
    scores = cross_val_predict(calibrated, x[FEATURES], y, cv=outer, method='predict_proba', n_jobs=1)[:, 1]
    results['base_median_balanced_logistic_sigmoid'] = {'roc_auc': float(roc_auc_score(y, scores)), 'average_precision': float(average_precision_score(y, scores)), 'brier_score': float(brier_score_loss(y, scores))}
    result = {'status':'exploratory_unweighted_development_only', 'n':len(y), 'positive_cases':int(y.sum()), 'outer_folds':4, 'inner_folds':3, 'seed':SEED, 'sedentary_missing':int(x.PAD680.isna().sum()), 'results':results, 'limitations':['multiple comparisons and model selection can produce optimistic results', 'previously examined data; no fresh external validation', 'unweighted, non-survey-adjusted results', 'balanced model scores may be uncalibrated']}
    path=Path(__file__).resolve().parent / 'expanded_results.json'
    path.write_text(json.dumps(result, indent=2),encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
