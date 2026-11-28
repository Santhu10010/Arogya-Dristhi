"""Exploratory cross-cycle evaluation. Both cycles were previously inspected."""
import json
from pathlib import Path

from sklearn.calibration import CalibratedClassifierCV
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from train import DEVELOPMENT, EXTERNAL, FEATURES, SEED, _read, build_cohort


def load(cohort):
    data = build_cohort(cohort)
    activity = _read(cohort, 'PAQ')[['SEQN', 'PAD680']].copy()
    activity['PAD680'] = activity.PAD680.where(activity.PAD680.between(0, 1440))
    return data.merge(activity, on='SEQN', how='left', validate='one_to_one')


def main():
    cohorts = {'2021_2023': load(DEVELOPMENT), '2017_2020': load(EXTERNAL)}
    results = []
    for training, testing in [('2021_2023', '2017_2020'), ('2017_2020', '2021_2023')]:
        for activity in [False, True]:
            features = FEATURES + (['PAD680'] if activity else [])
            for balanced in [False, True]:
                base = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, class_weight='balanced' if balanced else None, max_iter=2000, random_state=SEED))
                model = CalibratedClassifierCV(base, method='sigmoid', cv=StratifiedKFold(3, shuffle=True, random_state=SEED))
                train, test = cohorts[training], cohorts[testing]
                model.fit(train[features], train.target)
                scores = model.predict_proba(test[features])[:, 1]
                results.append({'training_cycle':training, 'test_cycle':testing, 'sedentary_included':activity, 'balanced':balanced, 'n':len(test), 'positive_cases':int(test.target.sum()), 'roc_auc':float(roc_auc_score(test.target,scores)), 'average_precision':float(average_precision_score(test.target,scores)), 'brier_score':float(brier_score_loss(test.target,scores))})
    report={'status':'exploratory_previously_inspected_cycles','limitations':['unweighted','both cycles previously inspected; no confirmatory validation','multiple comparisons and cross-cycle questionnaire changes','calibration is evaluated but not independently reproduced'], 'results':results}
    path=Path(__file__).resolve().parent/'cross_cycle_results.json'
    path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
