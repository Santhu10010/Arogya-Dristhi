"""Exploratory model comparison on the original development training split only.

No internal test or previously inspected external cohort is used here.
Results are unweighted and do not establish clinical performance.
"""
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, precision_recall_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from train import DEVELOPMENT, FEATURES, SEED, build_cohort


def main():
    cohort = build_cohort(DEVELOPMENT)
    x = cohort[FEATURES]
    y = cohort['target']
    x_train, _, y_train, _ = train_test_split(x, y, test_size=.30, stratify=y, random_state=SEED)
    models = {
        'logistic': make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=2000, random_state=SEED)),
        'balanced_logistic': make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, class_weight='balanced', max_iter=2000, random_state=SEED)),
        'random_forest': make_pipeline(SimpleImputer(strategy='median'), RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=10, random_state=SEED, n_jobs=1)),
        'gradient_boosting': make_pipeline(SimpleImputer(strategy='median'), HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=7, l2_regularization=1, random_state=SEED)),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    results = {}
    for name, model in models.items():
        scores = cross_val_predict(model, x_train, y_train, cv=cv, method='predict_proba', n_jobs=1)[:, 1]
        precision, recall, thresholds = precision_recall_curve(y_train, scores)
        # Exploratory operating point: maximize precision subject to >=80% recall.
        eligible = np.flatnonzero(recall[:-1] >= .8)
        i = eligible[np.argmax(precision[eligible])]
        results[name] = {'roc_auc': float(roc_auc_score(y_train, scores)), 'average_precision': float(average_precision_score(y_train, scores)), 'exploratory_cutoff': float(thresholds[i]), 'recall': float(recall[i]), 'precision': float(precision[i])}
    result = {'status': 'exploratory_development_only', 'training_records': len(y_train), 'positive_cases': int(y_train.sum()), 'folds': 5, 'seed': SEED, 'results': results}
    path = Path(__file__).resolve().parent / 'exploratory_results.json'
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
