"""Loading OptionsDX SPX option chains and the FRED reference series."""

from pathlib import Path

import pandas as pd


def load_option_chain(file_path: str | Path) -> pd.DataFrame:
    """
    Load one monthly OptionsDX file.

    Column names are lower-cased and stripped of spaces and brackets
    (`[C_BID]` becomes `c_bid`); `quote_date` and `expire_date` are parsed as
    dates. Each row holds the call and put quotes of one strike and expiry.
    """
    df = pd.read_csv(file_path, skipinitialspace=True)
    df.columns = df.columns.str.lower().str.strip().str.strip("[]")
    df["quote_date"] = pd.to_datetime(df["quote_date"])
    df["expire_date"] = pd.to_datetime(df["expire_date"])
    return df


def load_option_dataset(directory: str | Path) -> pd.DataFrame:
    """
    Load and concatenate every `spx_eod*.txt` file in a directory.

    Files are read in name order. Raises FileNotFoundError if none match.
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
    Compare quote dates with a reference list of trading days.

    Returns `(missing, extra)`: trading days with no quotes, and quote dates
    that are not trading days. Both are sorted.
    """
    observed = pd.DatetimeIndex(quote_dates.dt.normalize().unique())
    reference = pd.DatetimeIndex(reference_dates).normalize().unique()
    missing = pd.DatetimeIndex(reference.difference(observed), freq=None)
    extra = pd.DatetimeIndex(observed.difference(reference), freq=None)
    return missing, extra


def load_reference_closes(path: str | Path) -> pd.Series:
    """Daily S&P 500 closes from FRED, indexed by date; NaN on holidays."""
    df = pd.read_csv(path, skipinitialspace=True)
    df.columns = df.columns.str.strip()
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    df["SP500"] = pd.to_numeric(df["SP500"], errors="coerce")
    return df.set_index("observation_date")["SP500"].rename("reference_close")


def load_fed_target_range(
    lower_path: str | Path, upper_path: str | Path
) -> pd.DataFrame:
    """
    Fed funds target range from the FRED series DFEDTARL and DFEDTARU.

    Returns columns `lower` and `upper` in percent, indexed by date. Raises
    ValueError if the lower bound is above the upper one (files swapped).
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
    Compare the vendor's `underlying_last` with the reference close, per day.

    Returns one row per quote date with `vendor_spot`, `reference_close`,
    `diff_points` and `diff_bps`. Raises ValueError if the vendor spot is
    not constant within a day.
    """
    observed_spot = quotes.groupby("quote_date")["underlying_last"].agg(["min", "max"])
    bad_dates = observed_spot[observed_spot["max"] - observed_spot["min"] > tolerance]
    if not bad_dates.empty:
        raise ValueError(f"Spot varies within a day on: {bad_dates.index.tolist()}")
    result = observed_spot["min"].to_frame("vendor_spot").join(closes)
    result["diff_points"] = result["vendor_spot"] - result["reference_close"]
    result["diff_bps"] = (result["vendor_spot"] / result["reference_close"] - 1) * 10**4
    return result
