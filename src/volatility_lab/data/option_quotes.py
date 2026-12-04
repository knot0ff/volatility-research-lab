"""Turning raw option chains into a clean long-format quote sample."""

from collections.abc import Callable, Mapping
from pathlib import Path

import numpy as np
import pandas as pd

from volatility_lab.data.market_data import load_option_chain, load_option_dataset

QuoteRule = Callable[[pd.DataFrame], pd.Series]

# Columns that must hold finite numbers.
NUMERIC_COLUMNS = ["bid", "ask", "dte", "strike", "underlying_last"]

# Filters applied in this order by `clean_quote_sample`; True keeps the row.
QUOTE_RULES: dict[str, QuoteRule] = {
    "finite values": lambda x: np.isfinite(x[NUMERIC_COLUMNS]).all(axis=1),
    "dte > 0": lambda x: x["dte"] > 0,
    "bid > 0": lambda x: x["bid"] > 0,
    "spread > 0": lambda x: x["ask"] - x["bid"] > 0,
    "strike > 0": lambda x: x["strike"] > 0,
    "spot > 0": lambda x: x["underlying_last"] > 0,
}


def prepare_quote_sample(df: pd.DataFrame) -> pd.DataFrame:
    """
    Split each wide row (call and put of one strike) into two long rows.

    Calls come first, then puts. Adds `option_type` and renames the quote
    columns to `bid` and `ask`.
    """
    call_quotes = pd.DataFrame(
        {
            "strike": df["strike"],
            "option_type": "call",
            "underlying_last": df["underlying_last"],
            "bid": df["c_bid"],
            "ask": df["c_ask"],
            "dte": df["dte"],
            "quote_unixtime": df["quote_unixtime"],
            "expire_unix": df["expire_unix"],
            "quote_date": df["quote_date"],
            "expire_date": df["expire_date"],
        }
    )
    put_quotes = pd.DataFrame(
        {
            "strike": df["strike"],
            "option_type": "put",
            "underlying_last": df["underlying_last"],
            "bid": df["p_bid"],
            "ask": df["p_ask"],
            "dte": df["dte"],
            "quote_unixtime": df["quote_unixtime"],
            "expire_unix": df["expire_unix"],
            "quote_date": df["quote_date"],
            "expire_date": df["expire_date"],
        }
    )
    all_quotes = pd.concat([call_quotes, put_quotes], ignore_index=True)
    return all_quotes


def clean_quote_sample(
    df: pd.DataFrame, rules: Mapping[str, QuoteRule] = QUOTE_RULES
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Apply the filters in order and report how many rows each one removed.

    Each rule sees only the rows left by the earlier ones, so every removed
    row is counted once. Returns the kept rows (original index) and a report
    with columns `rule`, `removed` and `remaining`.
    """
    quotes = df
    report = []
    for name, rule in rules.items():
        keep = rule(quotes)
        report.append(
            {"rule": name, "removed": int((~keep).sum()), "remaining": int(keep.sum())}
        )
        quotes = quotes.loc[keep]
    report = pd.DataFrame(report)
    return quotes, report


def compute_quote_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add `mid_price`, `absolute_spread`, `relative_spread` (spread / mid) and
    `log_moneyness`.

    Log-moneyness here is ln(K / spot), not ln(K / F): it is only used to
    describe spreads, before forwards are estimated.
    """
    clean_quote = df.copy()
    clean_quote["mid_price"] = (clean_quote["ask"] + clean_quote["bid"]) / 2
    clean_quote["absolute_spread"] = clean_quote["ask"] - clean_quote["bid"]
    clean_quote["relative_spread"] = (
        clean_quote["absolute_spread"] / clean_quote["mid_price"]
    )
    clean_quote["log_moneyness"] = np.log(clean_quote["strike"]) - np.log(
        clean_quote["underlying_last"]
    )
    return clean_quote


def build_quote_sample(
    chains: pd.DataFrame, rules: Mapping[str, QuoteRule] = QUOTE_RULES
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Prepare, filter and add features in one call.

    Returns the clean quotes and the filter report.
    """
    quotes = prepare_quote_sample(chains)
    quotes, report = clean_quote_sample(quotes, rules)
    return compute_quote_features(quotes), report


def load_quotes(path: str | Path) -> pd.DataFrame:
    """
    Clean long-format quotes from one OptionsDX file or a folder of them.

    Shortcut for loading the chains and running `build_quote_sample`; use
    that function directly if you need the filter report.
    """
    path = Path(path)
    chains = load_option_dataset(path) if path.is_dir() else load_option_chain(path)
    quotes, _ = build_quote_sample(chains)
    return quotes


def select_slice(quotes: pd.DataFrame, date, dte: float) -> pd.DataFrame:
    """Quotes of one date for the expiry whose dte is closest to `dte`."""
    day = quotes[quotes["quote_date"] == pd.Timestamp(date)]
    expiries = day.groupby("expire_date")["dte"].first()
    expiry = (expiries - dte).abs().idxmin()
    return day[day["expire_date"] == expiry]
