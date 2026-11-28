"""Exploratory 2021-to-2022 BRFSS experiment; existing UI is not changed."""
import hashlib
import json
import zipfile
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data' / 'brfss_older_years'
FEATURES = ['age_group', 'recorded_sex', 'bmi', 'current_smoker', 'leisure_time_activity', 'general_health', 'physical_unhealthy_days', 'mental_unhealthy_days']
NEEDED = ['DIABETE4', '_AGEG5YR', 'SEXVAR', '_BMI5', '_SMOKER3', '_TOTINDA', 'GENHLTH', 'PHYSHLTH', 'MENTHLTH']


def obtain(year, columns=NEEDED):
    DATA.mkdir(parents=True, exist_ok=True)
    archive = DATA / f'LLCP{year}XPT.zip'
    url = f'https://www.cdc.gov/brfss/annual_data/{year}/files/LLCP{year}XPT.zip'
    if not archive.exists():
        print(f'Downloading {year} from CDC...', flush=True)
        urlretrieve(url, archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(archive) as zipped:
        names = [name for name in zipped.namelist() if name.strip().lower().endswith('.xpt')]
        if len(names) != 1:
            raise ValueError(f'Expected exactly one XPT in {archive.name}: {names}')
        chunks = []
        with zipped.open(names[0]) as file:
            for chunk in pd.read_sas(file, format='xport', chunksize=25000):
                missing = set(columns) - set(chunk.columns)
                if missing:
                    raise ValueError(f'{year}: missing columns {sorted(missing)}')
                chunks.append(chunk[list(columns)])
        return pd.concat(chunks, ignore_index=True), {'url':url, 'archive_sha256':digest}


def prepare(raw):
    data = raw.loc[raw.DIABETE4.isin([1, 3])].copy()
    x = pd.DataFrame(index=data.index)
    x['age_group'] = data['_AGEG5YR'].where(data['_AGEG5YR'].between(1, 13))
    x['recorded_sex'] = data['SEXVAR'].map({1:1, 2:0})
    x['bmi'] = (data['_BMI5'] / 100).where(data['_BMI5'].between(1200, 8000))
    x['current_smoker'] = data['_SMOKER3'].map({1:1, 2:1, 3:0, 4:0})
    x['leisure_time_activity'] = data['_TOTINDA'].map({1:1, 2:0})
    x['general_health'] = data['GENHLTH'].where(data['GENHLTH'].between(1, 5))
    for source, dest in [('PHYSHLTH','physical_unhealthy_days'), ('MENTHLTH','mental_unhealthy_days')]:
        x[dest] = data[source].where(data[source].between(1, 30)).mask(data[source] == 88, 0)
    return x, (data.DIABETE4 == 1).astype(int)


def main():
    raw_train, train_source = obtain(2021)
    raw_test, test_source = obtain(2022)
    x_train, y_train = prepare(raw_train)
    x_test, y_test = prepare(raw_test)
    model = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=1000, random_state=42))
    model.fit(x_train, y_train)
    scores = model.predict_proba(x_test)[:,1]
    prediction = scores >= .5
    tn, fp, fn, tp = confusion_matrix(y_test, prediction, labels=[0,1]).ravel()
    metrics = {'roc_auc':float(roc_auc_score(y_test,scores)), 'average_precision':float(average_precision_score(y_test,scores)), 'accuracy':float(accuracy_score(y_test,prediction)), 'precision':float(precision_score(y_test,prediction,zero_division=0)), 'recall':float(recall_score(y_test,prediction,zero_division=0)), 'specificity':float(tn/(tn+fp)), 'brier_score':float(brier_score_loss(y_test,scores)), 'confusion_matrix':{'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)}}
    report={'status':'exploratory_unweighted_not_clinical', 'target':'self-reported diagnosed diabetes, DIABETE4 1 versus 3', 'train_year':2021, 'test_year':2022, 'training_rows':len(y_train), 'test_rows':len(y_test), 'training_positive':int(y_train.sum()), 'test_positive':int(y_test.sum()), 'features':FEATURES, 'threshold':.5, 'metrics':metrics, 'sources':[train_source,test_source], 'limitations':['unweighted exploratory sample metrics, no survey design confidence intervals', 'independent reproduction of original model preparation unavailable', 'outcome is self-reported prior diagnosis, not future or undiagnosed diabetes', 'not personal risk, clinical screening or referral advice']}
    (Path(__file__).parent/'older_years_results.json').write_text(json.dumps(report,indent=2), encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
