"""Download a separate 2015–2016 cycle without opening or analyzing it."""
import csv
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen
import hashlib

from train import RAW_ROOT


def main():
    directory = RAW_ROOT / 'holdout_2015_2016'
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for stem in ('DEMO_I', 'BMX_I', 'BPX_I', 'SMQ_I', 'PAQ_I', 'DIQ_I', 'GHB_I', 'GLU_I', 'MCQ_I'):
        path = directory / f'{stem}.XPT'
        if path.exists():
            raise FileExistsError(f'Refusing to overwrite {path}')
        url = f'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/{stem}.XPT'
        with urlopen(url, timeout=60) as response:
            data = response.read()
        path.write_bytes(data)
        rows.append({'file': path.name, 'url': url, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'retrieved_utc': datetime.now(UTC).isoformat()})
        print(f'Downloaded {path.name}', flush=True)
    with (directory / 'SHA256SUMS.tsv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['file', 'url', 'bytes', 'sha256', 'retrieved_utc'], delimiter='\t')
        writer.writeheader()
        writer.writerows(rows)
    print('Downloaded only; no participant records were opened or scored.')


if __name__ == '__main__':
    main()
