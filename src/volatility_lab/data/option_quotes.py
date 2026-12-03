"""Option quote normalization, filtering, and feature computation."""

from collections.abc import Callable, Mapping

import numpy as np
import pandas as pd

QuoteRule = Callable[[pd.DataFrame], pd.Series]

# Columns that every admissible quote must hold as finite numbers.
NUMERIC_COLUMNS = ["bid", "ask", "dte", "strike", "underlying_last"]

# Admissibility rules, applied in this order by `clean_quote_sample`.
# Each rule maps a quote table to a boolean Series: True keeps the row.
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
    Convert wide-format option chains to long format.

    Each input row holds the call and the put quotes for one quote time,
    expiry, and strike. The output has one row per option.

    Parameters
    ----------
    df : pd.DataFrame
        Option chains with normalized column names, as returned by
        `load_option_dataset`.

    Returns
    -------
    pd.DataFrame
        Twice as many rows as `df`: all calls first, then all puts. Columns are
        `strike`, `option_type` ("call" or "put"), `underlying_last`, `bid`,
        `ask`, `dte`, `quote_unixtime`, `expire_unix`, `quote_date`, and
        `expire_date`.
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
    Filter option quotes according to admissibility rules.

    Rules are applied in order, each to the rows left by the previous rules.
    A row removed by an earlier rule is therefore counted only once, and the
    `removed` counts sum to the total number of rows removed. The order changes
    how removals are attributed to rules, but not the final sample.

    Parameters
    ----------
    df : pd.DataFrame
        Long-format quotes, as returned by `prepare_quote_sample`.
    rules : Mapping[str, QuoteRule], optional
        Rule names mapped to functions that return a boolean Series for a quote
        table, where True keeps the row. Defaults to `QUOTE_RULES`.

    Returns
    -------
    quotes : pd.DataFrame
        Rows of `df` that satisfy every rule, with their original index.
    report : pd.DataFrame
        One row per rule, in order, with columns `rule`, `removed` (rows removed
        by this rule), and `remaining` (rows left after it).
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
    Compute mid-prices, bid-ask spreads, and spot log-moneyness.

    Parameters
    ----------
    df : pd.DataFrame
        Quotes with strictly positive `bid`, `ask`, `strike`, and
        `underlying_last`, as returned by `clean_quote_sample`.

    Returns
    -------
    pd.DataFrame
        A copy of `df` with four added columns:

        - `mid_price`: (ask + bid) / 2.
        - `absolute_spread`: ask - bid, in index points.
        - `relative_spread`: absolute_spread / mid_price, as a fraction.
        - `log_moneyness`: log(strike / underlying_last). This uses the spot
          price, not the forward price.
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
    Turn raw option chains into a clean long-format sample with quote features.

    Runs `prepare_quote_sample`, `clean_quote_sample`, and
    `compute_quote_features` in this order.

    Parameters
    ----------
    chains : pd.DataFrame
        Wide-format option chains, as returned by `load_option_chain` or
        `load_option_dataset`.
    rules : Mapping[str, QuoteRule], optional
        Admissibility rules passed to `clean_quote_sample`.

    Returns
    -------
    quotes : pd.DataFrame
        One row per admissible option, with the columns added by
        `compute_quote_features`.
    report : pd.DataFrame
        The per-rule filter report from `clean_quote_sample`.
    """
    quotes = prepare_quote_sample(chains)
    quotes, report = clean_quote_sample(quotes, rules)
    return compute_quote_features(quotes), report
