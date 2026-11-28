"""
NHANES 2021-2023 Data Downloader and Parser for Lifestyle Module.

Downloads and parses NHANES XPT files (SLQ_L.xpt, PAQ_L.xpt, SMQ_L.xpt, DEMO_L.xpt)
from official CDC URLs or local cache.
Handles join by SEQN, filters for adults (age >= 18),
treats unknown/refused/missing values as missing (NaN), not zero:
- Sleep duration (SLD012): target SLD012 < 7 hours (binary sleep insufficiency target). Never used as input.
- Physical activity (PAQ): PAD790Q, PAD790U, PAD800 (moderate) and PAD810Q, PAD810U, PAD820 (vigorous) converted into minutes/week. Sedentary PAD680 to minutes/day.
- Smoking status (SMQ): SMQ020 / SMQ040 status (current smoker vs non-smoker).
- Demographics (DEMO): RIDAGEYR (age), RIAGENDR (gender/sex).
"""
import os
import io
import urllib.request
from pathlib import Path
from typing import Dict, Any
import pandas as pd
import numpy as np

# Official CDC URLs for NHANES 2021-2023
NHANES_URLS = {
    "DEMO": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
    "SLQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SLQ_L.xpt",
    "PAQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/PAQ_L.xpt",
    "SMQ": "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/SMQ_L.xpt",
}


def verify_xpt_file(file_path: Path) -> bool:
    """Verify that file is a valid XPORT file and not an HTML error page or corrupted."""
    if not file_path.exists() or file_path.stat().st_size == 0:
        return False
    try:
        with open(file_path, "rb") as f:
            header = f.read(512)
        header_lower = header.lower()
        if b"<!doctype" in header_lower or b"<html" in header_lower or b"<head" in header_lower:
            return False
        pd.read_sas(file_path, format="xport")
        return True
    except Exception:
        return False


def download_nhanes_files(cache_dir: Path = Path("data/raw/lifestyle")) -> Dict[str, Path]:
    """Download NHANES XPT files from CDC or use cached validated files."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    paths = {}

    for key, url in NHANES_URLS.items():
        file_path = cache_dir / f"{key}_L.XPT"
        if file_path.exists() and verify_xpt_file(file_path):
            print(f"Using cached valid NHANES file: {file_path}")
            paths[key] = file_path
            continue

        print(f"Downloading {key} from {url}...")
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 Arogya Dristhi-Research"}
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                content = response.read()
                # Check for HTML error page
                if b"<!DOCTYPE" in content[:100] or b"<html" in content[:100] or b"<!doctype" in content[:100]:
                    raise ValueError(f"Downloaded content for {key} is an HTML page, not a valid XPT file.")

                temp_path = cache_dir / f"{key}_temp.XPT"
                temp_path.write_bytes(content)
                if not verify_xpt_file(temp_path):
                    temp_path.unlink(missing_ok=True)
                    raise ValueError(f"Downloaded file for {key} is not a valid XPT format.")

                temp_path.rename(file_path)
                paths[key] = file_path
                print(f"Successfully downloaded and verified {key} ({len(content)} bytes)")
        except Exception as e:
            print(f"Warning: Could not download {key} from CDC URL: {e}")
            alt_path = cache_dir / f"{key.lower()}_l.xpt"
            if alt_path.exists() and verify_xpt_file(alt_path):
                paths[key] = alt_path
            else:
                raise FileNotFoundError(f"Could not download or find valid local cache for NHANES {key} at {file_path}: {e}")

    return paths


def convert_to_weekly_minutes(freq: pd.Series, unit: pd.Series, duration: pd.Series) -> pd.Series:
    """Convert frequency, unit, and duration into minutes per week, treating missing/refused as NaN.
    Supports unit codes: 'W', 'D', 'M', 'Y' as well as numeric codes 1, 2, 3.
    """
    f = pd.to_numeric(freq, errors='coerce')
    d = pd.to_numeric(duration, errors='coerce')

    # Map string unit codes or numeric unit codes
    def map_unit(val):
        if pd.isna(val):
            return np.nan
        if isinstance(val, (int, float, np.number)):
            iv = int(val)
            if iv in (1, 2, 3):
                return iv
            return np.nan
        val_str = str(val).strip().upper()
        if val_str in ('W', '1', 'WEEK'):
            return 1
        elif val_str in ('M', '2', 'MONTH'):
            return 2
        elif val_str in ('Y', '3', 'YEAR'):
            return 3
        elif val_str in ('D', 'DAY'):
            return 'D'
        try:
            iv = int(float(val_str))
            if iv in (1, 2, 3):
                return iv
            return np.nan
        except ValueError:
            return np.nan

    u = unit.apply(map_unit)

    # Exclude missing / refused / unknown codes (e.g. >= 77 for freq/duration)
    f = f.where((f.notna()) & (f < 77))
    d = d.where((d.notna()) & (d < 777))

    weekly_mins = []
    for fi, ui, di in zip(f, u, d):
        if pd.isna(fi) or pd.isna(ui) or pd.isna(di):
            weekly_mins.append(np.nan)
        else:
            if ui == 1:
                weekly_mins.append(fi * di)
            elif ui == 2:
                weekly_mins.append((fi * di * 12) / 52)
            elif ui == 3:
                weekly_mins.append((fi * di) / 52)
            elif ui == 'D':
                weekly_mins.append(fi * di * 7)
            else:
                weekly_mins.append(np.nan)
    return pd.Series(weekly_mins, index=freq.index)


def parse_nhanes_lifestyle_data(cache_dir: Path = Path("data/raw/lifestyle")) -> pd.DataFrame:
    """
    Download, parse, join, and clean NHANES 2021-2023 datasets for the lifestyle module.
    Uses approved variables:
    - Target: SLD012 < 7
    - Inputs: age, sex, moderate_activity_minutes_week (PAD790Q, PAD790U, PAD800),
      vigorous_activity_minutes_week (PAD810Q, PAD810U, PAD820),
      sedentary_minutes_day (PAD680), current_smoker (SMQ020, SMQ040).
    Never includes SEQN or any sleep variable in model inputs.
    """
    paths = download_nhanes_files(cache_dir)

    def read_xpt(p: Path) -> pd.DataFrame:
        try:
            return pd.read_sas(p, format='xport', encoding='infer')
        except Exception as e:
            print(f"Error reading XPT with pandas read_sas for {p}: {e}")
            raise ValueError(f"Failed to parse XPT file {p}: {e}")

    print("Parsing NHANES XPT files...")
    demo_df = read_xpt(paths["DEMO"])
    slq_df = read_xpt(paths["SLQ"])
    paq_df = read_xpt(paths["PAQ"])
    smq_df = read_xpt(paths["SMQ"])

    for df in [demo_df, slq_df, paq_df, smq_df]:
        if 'SEQN' in df.columns:
            df['SEQN'] = df['SEQN'].astype(float)
        else:
            raise ValueError("Dataset missing required SEQN column.")

    print("Merging datasets on SEQN...")
    df = demo_df.merge(slq_df, on='SEQN', how='left')
    df = df.merge(paq_df, on='SEQN', how='left')
    df = df.merge(smq_df, on='SEQN', how='left')

    if 'RIDAGEYR' in df.columns:
        df = df[df['RIDAGEYR'] >= 18].copy()
    else:
        raise ValueError("DEMO dataset missing RIDAGEYR column.")

    print(f"Filtered adult cohort size: {len(df)}")

    # Target: SLD012 < 7 hours
    if 'SLD012' in df.columns:
        sld = pd.to_numeric(df['SLD012'], errors='coerce')
        sld = sld.where((sld.notna()) & (sld < 70))
        df['target'] = np.where(sld.isna(), np.nan, (sld < 7.0).astype(int))
    else:
        raise ValueError("SLQ dataset missing SLD012 column.")

    df['age'] = pd.to_numeric(df['RIDAGEYR'], errors='coerce')

    if 'RIAGENDR' in df.columns:
        df['sex'] = pd.to_numeric(df['RIAGENDR'], errors='coerce').apply(lambda x: 1 if x == 1 else (0 if x == 2 else np.nan))
    else:
        df['sex'] = np.nan

    # Moderate physical activity using PAD790Q, PAD790U, PAD800
    if all(col in df.columns for col in ['PAD790Q', 'PAD790U', 'PAD800']):
        df['moderate_activity_minutes_week'] = convert_to_weekly_minutes(df['PAD790Q'], df['PAD790U'], df['PAD800'])
    else:
        df['moderate_activity_minutes_week'] = np.nan

    # Vigorous physical activity using PAD810Q, PAD810U, PAD820
    if all(col in df.columns for col in ['PAD810Q', 'PAD810U', 'PAD820']):
        df['vigorous_activity_minutes_week'] = convert_to_weekly_minutes(df['PAD810Q'], df['PAD810U'], df['PAD820'])
    else:
        df['vigorous_activity_minutes_week'] = np.nan

    # Sedentary minutes per day using PAD680
    if 'PAD680' in df.columns:
        pad680 = pd.to_numeric(df['PAD680'], errors='coerce')
        pad680 = pad680.where((pad680.notna()) & (pad680 < 7000))
        df['sedentary_minutes_day'] = pad680
    else:
        df['sedentary_minutes_day'] = np.nan

    # Smoking status
    if 'SMQ020' in df.columns and 'SMQ040' in df.columns:
        smq020 = pd.to_numeric(df['SMQ020'], errors='coerce').replace({7: np.nan, 9: np.nan})
        smq040 = pd.to_numeric(df['SMQ040'], errors='coerce').replace({7: np.nan, 9: np.nan})
        # Keep uncertain current-use answers missing; treating them as non-smokers
        # would silently turn refused/unknown values into a false negative.
        current_smoker = pd.Series(np.nan, index=df.index, dtype=float)
        current_smoker.loc[smq020 == 2] = 0.0
        current_smoker.loc[(smq020 == 1) & (smq040 == 3)] = 0.0
        current_smoker.loc[(smq020 == 1) & smq040.isin([1, 2])] = 1.0
        df['current_smoker'] = current_smoker
    else:
        df['current_smoker'] = np.nan

    feature_cols = [
        'age',
        'sex',
        'moderate_activity_minutes_week',
        'vigorous_activity_minutes_week',
        'sedentary_minutes_day',
        'current_smoker'
    ]

    # Ensure SEQN or sleep variables are NEVER in feature_cols
    for sleep_col in ['sleep_hours', 'SLD012', 'SEQN']:
        if sleep_col in feature_cols:
            raise ValueError(f"Target leakage risk: {sleep_col} found in model input feature columns!")

    model_df = df[feature_cols + ['target']].dropna(subset=['target']).copy()
    print(f"Parsed lifestyle dataset shape ready for training: {model_df.shape}")
    return model_df


if __name__ == "__main__":
    df = parse_nhanes_lifestyle_data()
    print(df.head())
