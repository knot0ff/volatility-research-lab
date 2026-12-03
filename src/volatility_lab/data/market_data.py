"""Loading and date auditing of OptionsDX SPX end-of-day option chain files."""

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


def audit_trading_calendar(
    quote_dates: pd.Series, reference_dates: pd.DatetimeIndex
) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """
    Compare the dates present in the data with a reference trading calendar.

    The reference defines the audited period: dates outside it are reported as
    extra, and gaps at its start or end are reported as missing.

    Parameters
    ----------
    quote_dates : pd.Series
        Quote date of every row; repeated dates are allowed.
    reference_dates : pd.DatetimeIndex
        Every trading day of the audited period, from an independent source.

    Returns
    -------
    missing : pd.DatetimeIndex
        Trading days with no rows in the data, in date order.
    extra : pd.DatetimeIndex
        Dates in the data that are not trading days, in date order.
    """
    observed = pd.DatetimeIndex(quote_dates.dt.normalize().unique())
    reference = pd.DatetimeIndex(reference_dates).normalize().unique()
    missing = pd.DatetimeIndex(reference.difference(observed), freq=None)
    extra = pd.DatetimeIndex(observed.difference(reference), freq=None)
    return missing, extra


def load_reference_closes(path: str | Path) -> pd.Series:
    """Daily index closes indexed by date; NaN on days the exchange was closed."""
    df = pd.read_csv(path, skipinitialspace=True)
    df.columns = df.columns.str.strip()
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    df["SP500"] = pd.to_numeric(df["SP500"], errors="coerce")
    return df.set_index("observation_date")["SP500"].rename("reference_close")
