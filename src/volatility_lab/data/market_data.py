from pathlib import Path

import pandas as pd


def load_option_chain(file_path: str | Path) -> pd.DataFrame:
    """
    Load and normalize a monthly option chain dataset
    """
    df = pd.read_csv(file_path, skipinitialspace=True)
    df.columns = df.columns.str.lower().str.strip().str.strip("[]")
    df["quote_date"] = pd.to_datetime(df["quote_date"])
    df["expire_date"] = pd.to_datetime(df["expire_date"])
    return df


def load_option_dataset(directory: str | Path) -> pd.DataFrame:
    """
    Load and combine monthly option datasets
    """
    list_of_files = sorted(Path(directory).glob("spx_eod*.txt"))
    if not list_of_files:
        raise FileNotFoundError(f"No option chain files found in {directory}")
    dataframes = [load_option_chain(file) for file in list_of_files]
    return pd.concat(dataframes, ignore_index=True)
