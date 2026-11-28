"""Exploratory pooled-cycle comparisons; the reserved 2015 cycle is never read."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier, ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from cross_cycle_experiment import load
from train import DEVELOPMENT, EXTERNAL, FEATURES, SEED


def main():
    development = load(DEVELOPMENT)
    other = load(EXTERNAL)
    x = pd.concat([development[FEATURES], other[FEATURES]], ignore_index=True)
    y = pd.concat([development.target, other.target], ignore_index=True)
    models = {
        'logistic': make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(C=.1, max_iter=2000, random_state=SEED)),
        'polynomial_logistic': make_pipeline(SimpleImputer(), StandardScaler(), PolynomialFeatures(degree=2, include_bias=False), StandardScaler(), LogisticRegression(C=.01, max_iter=2000, random_state=SEED)),
        'forest': make_pipeline(SimpleImputer(), RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=10, n_jobs=1, random_state=SEED)),
        'extra_trees': make_pipeline(SimpleImputer(), ExtraTreesClassifier(n_estimators=300, max_depth=5, min_samples_leaf=10, n_jobs=1, random_state=SEED)),
        'gradient_boost': make_pipeline(SimpleImputer(), HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=7, l2_regularization=1, random_state=SEED)),
    }
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    results = {}
    for name, model in models.items():
        scores = cross_val_predict(model, x, y, cv=folds, method='predict_proba', n_jobs=1)[:, 1]
        results[name] = {'roc_auc': float(roc_auc_score(y, scores)), 'average_precision': float(average_precision_score(y, scores)), 'brier_score': float(brier_score_loss(y, scores))}
        print(name, results[name], flush=True)
    manifest = Path(__file__).resolve().parents[2] / 'data' / 'nhanes_diabetes' / 'raw' / 'SHA256SUMS.tsv'
    report = {'status': 'exploratory_previously_inspected_pooled_cycles', 'sample_count':len(y), 'positive_count':int(y.sum()), 'features': FEATURES, 'folds': 5, 'seed': SEED, 'source_manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(), 'results':results, 'limitations':['Previously inspected cycles and multiple experiments; results are exploratory.', 'Unweighted evaluation and no survey-design confidence intervals.', 'No fresh external validation; not a personal health recommendation.']}
    path = Path(__file__).resolve().parent / 'pooled_results.json'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
