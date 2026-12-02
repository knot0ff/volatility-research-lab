"""Option quote normalization, filtering, and feature computation."""

import numpy as np
import pandas as pd


def prepare_quote_sample(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert wide-format option chains to long format.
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


def clean_quote_sample(df: pd.DataFrame) -> pd.DataFrame:
    """
    Filter option quotes according to admissibility conditions.
    """
    quotes = df
    numeric_columns = ["bid", "ask", "strike", "underlying_last", "dte"]
    mask = (
        (np.isfinite(quotes[numeric_columns]).all(axis=1))
        & ((quotes[numeric_columns] > 0).all(axis=1))
        & (quotes["ask"] > quotes["bid"])
    )
    return quotes.loc[mask].copy()


def compute_quote_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute mid-prices, bid-ask spreads, and spot log-moneyness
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
