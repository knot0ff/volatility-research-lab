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


def load_fed_target_range(
    lower_path: str | Path, upper_path: str | Path
) -> pd.DataFrame:
    """
    Load the lower and upper bounds of the Fed funds target range from FRED.

    Parameters
    ----------
    lower_path, upper_path : str or Path
        FRED CSV files of the series DFEDTARL and DFEDTARU: an
        `observation_date` column and one value column, in percent.

    Returns
    -------
    pd.DataFrame
        Columns `lower` and `upper`, in percent, indexed by date. Dates present
        in only one file get NaN in the other column.

    Raises
    ------
    ValueError
        If the lower bound exceeds the upper bound on any date.
    """
    bounds = {}
    for name, path in {"lower": lower_path, "upper": upper_path}.items():
        df = pd.read_csv(path, skipinitialspace=True)
        df.columns = df.columns.str.strip()
        df["observation_date"] = pd.to_datetime(df["observation_date"])
        values = df.set_index("observation_date").iloc[:, 0]
        bounds[name] = pd.to_numeric(values, errors="coerce")
    target = pd.DataFrame(bounds)
    inverted = target[target["lower"] > target["upper"]]
    if not inverted.empty:
        raise ValueError(f"Lower bound above upper bound on: {inverted.index.tolist()}")
    return target


def compare_spot_with_reference(
    quotes: pd.DataFrame, closes: pd.Series, tolerance: float = 1e-8
) -> pd.DataFrame:
    """
    Compare the vendor's daily spot with a reference index close.

    Parameters
    ----------
    quotes : pd.DataFrame
        Option rows with `quote_date` and `underlying_last` columns.
    closes : pd.Series
        Reference closes named `reference_close` and indexed by date, as
        returned by `load_reference_closes`.
    tolerance : float, optional
        Largest allowed spread of `underlying_last` within one quote date.

    Returns
    -------
    pd.DataFrame
        One row per quote date, indexed by `quote_date`, with columns
        `vendor_spot`, `reference_close`, `diff_points` (vendor minus
        reference, in index points), and `diff_bps` (relative difference, in
        basis points). `reference_close` is NaN on dates absent from `closes`.

    Raises
    ------
    ValueError
        If `underlying_last` varies by more than `tolerance` within a date.
    """
    observed_spot = quotes.groupby("quote_date")["underlying_last"].agg(["min", "max"])
    bad_dates = observed_spot[observed_spot["max"] - observed_spot["min"] > tolerance]
    if not bad_dates.empty:
        raise ValueError(f"Spot varies within a day on: {bad_dates.index.tolist()}")
    result = observed_spot["min"].to_frame("vendor_spot").join(closes)
    result["diff_points"] = result["vendor_spot"] - result["reference_close"]
    result["diff_bps"] = (result["vendor_spot"] / result["reference_close"] - 1) * 10**4
    return result
