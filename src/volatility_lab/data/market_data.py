"""Loading of OptionsDX SPX end-of-day option chain files."""

from pathlib import Path

import pandas as pd


def load_option_chain(file_path: str | Path) -> pd.DataFrame:
    """
    Load one monthly option chain file and normalize its column names.

    Column names are lower-cased and stripped of surrounding whitespace and
    square brackets, so `[C_BID]` becomes `c_bid`. The `quote_date` and
    `expire_date` columns are parsed as dates.

    Parameters
    ----------
    file_path : str or Path
        Path to a comma-separated OptionsDX file.

    Returns
    -------
    pd.DataFrame
        One row per quote time, expiry, and strike, holding both the call and
        the put quotes.
    """
    df = pd.read_csv(file_path, skipinitialspace=True)
    df.columns = df.columns.str.lower().str.strip().str.strip("[]")
    df["quote_date"] = pd.to_datetime(df["quote_date"])
    df["expire_date"] = pd.to_datetime(df["expire_date"])
    return df


def load_option_dataset(directory: str | Path) -> pd.DataFrame:
    """
    Load all monthly option chain files in a directory and combine them.

    Every file matching `spx_eod*.txt` is read, in file-name order. The columns
    of each file are not checked: a column missing from one file appears as
    missing values after concatenation.

    Parameters
    ----------
    directory : str or Path
        Directory holding the monthly files.

    Returns
    -------
    pd.DataFrame
        All rows of all files, with a new consecutive index.

    Raises
    ------
    FileNotFoundError
        If no file in `directory` matches `spx_eod*.txt`.
    """
    list_of_files = sorted(Path(directory).glob("spx_eod*.txt"))
    if not list_of_files:
        raise FileNotFoundError(f"No option chain files found in {directory}")
    dataframes = [load_option_chain(file) for file in list_of_files]
    return pd.concat(dataframes, ignore_index=True)
