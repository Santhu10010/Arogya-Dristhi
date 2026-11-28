"""Build an exploratory, development-only candidate; never promotes the UI model."""
import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from train import DEVELOPMENT, FEATURES, PROJECT_ROOT, SEED, build_cohort, metrics, reliability_table


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cohort = build_cohort(DEVELOPMENT)
    x, y = cohort[FEATURES], cohort.target
    train_x, holdout_x, train_y, holdout_y = train_test_split(x, y, test_size=.30, stratify=y, random_state=SEED)
    model = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, class_weight='balanced', max_iter=2000, random_state=SEED))
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_scores = cross_val_predict(model, train_x, train_y, cv=cv, method='predict_proba', n_jobs=1)[:, 1]
    precision, recall, thresholds = precision_recall_curve(train_y, cv_scores)
    eligible = np.flatnonzero(recall[:-1] >= .8)
    cutoff = float(thresholds[eligible[np.argmax(precision[eligible])]])
    model.fit(train_x, train_y)
    scores = model.predict_proba(holdout_x)[:, 1]
    output = PROJECT_ROOT / 'artifacts' / 'diabetes_nhanes' / 'v0.3.0_exploratory'
    output.mkdir(parents=True, exist_ok=True)
    artifact = output / 'model_pipeline.joblib'
    if artifact.exists():
        raise FileExistsError('Candidate already exists; preserve it and use a new version directory.')
    joblib.dump(model, artifact)
    split_path = output / 'split_definitions.json'
    split_path.write_text(json.dumps({'seed': SEED, 'train_seqn': cohort.loc[train_x.index, 'SEQN'].astype(int).tolist(), 'holdout_seqn': cohort.loc[holdout_x.index, 'SEQN'].astype(int).tolist()}, indent=2), encoding='utf-8')
    manifest = PROJECT_ROOT / 'data' / 'nhanes_diabetes' / 'raw' / 'SHA256SUMS.tsv'
    report = {
        'status': 'exploratory_not_for_release',
        'limitations': ['Previously inspected development cohort; holdout is not confirmatory.', 'Unweighted analysis; survey design and confidence intervals not accounted for.', 'Cutoff is a research choice, not a clinical or referral threshold.', 'Balanced class weights invalidate any assumption that scores are calibrated probabilities.'],
        'target': 'Concurrent laboratory-defined diabetes among adults without self-reported diabetes',
        'features': FEATURES, 'selection': 'balanced logistic based on exploratory development comparison',
        'threshold_selection': 'maximize precision with at least 80% recall on training out-of-fold predictions; exploratory',
        'training_rows': len(train_y), 'training_positives': int(train_y.sum()),
        'cutoff': cutoff, 'holdout_results': metrics(holdout_y, scores, cutoff),
        'holdout_reliability_table': reliability_table(holdout_y, scores),
        'artifact_sha256': sha256(artifact), 'split_sha256': sha256(split_path),
        'source_manifest_sha256': sha256(manifest),
        'versions': {'python': platform.python_version(), 'sklearn': sklearn.__version__, 'pandas': pd.__version__, 'numpy': np.__version__, 'joblib': joblib.__version__},
    }
    (output / 'evaluation_report.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
