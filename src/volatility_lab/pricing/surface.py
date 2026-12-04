"""Implied volatility surface from a clean quote sample."""

import numpy as np
import pandas as pd

from volatility_lab.data.option_quotes import select_slice
from volatility_lab.pricing.black76 import implied_volatilities
from volatility_lab.pricing.parity_forwards import (
    MIN_PAIRS,
    black76_inputs,
    count_pairs,
)

# Slices shorter than this are skipped: their parity fit is too noisy.
MIN_DTE = 7


def implied_volatility_surface(
    quotes: pd.DataFrame, min_dte: float = MIN_DTE
) -> pd.DataFrame:
    """
    Implied volatility of every OTM option, slice by slice.

    `quotes` is the output of `load_quotes` or `build_quote_sample`. For each
    quote date and expiry with at least `min_dte` days and `MIN_PAIRS`
    call-put pairs, F and D are fitted from parity and Black-76 is inverted
    for each OTM option.

    Returns the columns of `black76_inputs` plus `quote_date`, `expire_date`,
    `dte`, `iv`, `k` = ln(K / F) and `w` = iv**2 T.
    """
    parts = []
    for (quote_date, expire_date), quotes_slice in quotes.groupby(
        ["quote_date", "expire_date"]
    ):
        dte = quotes_slice["dte"].iloc[0]
        if dte < min_dte or count_pairs(quotes_slice) < MIN_PAIRS:
            continue
        inputs = black76_inputs(quotes_slice)
        inputs["iv"] = implied_volatilities(inputs)
        inputs["quote_date"] = quote_date
        inputs["expire_date"] = expire_date
        inputs["dte"] = dte
        parts.append(inputs)

    surface = pd.concat(parts, ignore_index=True)
    surface["k"] = np.log(surface["strike"] / surface["forward"])
    surface["w"] = surface["iv"] ** 2 * surface["maturity"]
    return surface


def volatility_at(smile: pd.DataFrame, k: float = 0.0) -> float:
    """
    Implied volatility of one smile at log-moneyness `k`.

    Linear interpolation between neighbouring strikes; NaN if `k` lies outside
    the quoted strikes. `k = 0` gives the ATM volatility.
    """
    smile = smile.sort_values("k")
    if (k >= smile["k"].min()) & (k <= smile["k"].max()):
        return np.interp(k, smile["k"], smile["iv"])
    else:
        return np.nan


def atm_skew(smile: pd.DataFrame, c: float = 0.5) -> float:
    """
    Slope d(iv)/dk of one smile at the money.

    A line is fitted to the points with |k| < c * sigma_ATM * sqrt(T). The
    window scales with the typical move to expiry: a fixed window in k is far
    too wide for short maturities, where it takes in the curved bottom of the
    smile and understates the slope. NaN if fewer than 3 points fall inside.
    """
    sigma_atm = volatility_at(smile)
    T = smile["maturity"].iloc[0]
    width = c * sigma_atm * np.sqrt(T)
    mask = abs(smile["k"]) < width
    near = smile[mask]
    if len(near) < 3:
        return np.nan
    slope, _ = np.polyfit(near["k"], near["iv"], deg=1)
    return slope


def smile_summary(surface: pd.DataFrame) -> pd.DataFrame:
    """One row per quote date and expiry with `dte`, `atm_vol` and `atm_skew`."""
    rows = []
    for (quote_date, expire_date), smile in surface.groupby(
        ["quote_date", "expire_date"]
    ):
        rows.append(
            {
                "quote_date": quote_date,
                "expire_date": expire_date,
                "dte": smile["dte"].iloc[0],
                "atm_vol": volatility_at(smile),
                "atm_skew": atm_skew(smile),
            }
        )
    return pd.DataFrame(rows)


def skew_exponent(summary: pd.DataFrame, min_dte: float = 0.0) -> float:
    """
    Exponent alpha of the power law |ATM skew| ~ dte**(-alpha).

    Least-squares slope of log|skew| on log(dte), over rows with
    `dte >= min_dte` and a finite negative skew.
    """
    ok = (summary["dte"] >= min_dte) & (summary["atm_skew"] < 0)
    rows = summary[ok]
    slope, _ = np.polyfit(np.log(rows["dte"]), np.log(-rows["atm_skew"]), deg=1)
    return -slope


def atm_volatility_series(quotes: pd.DataFrame, target_dte: int = 30) -> pd.DataFrame:
    """
    ATM implied volatility of the expiry closest to `target_dte`, day by day.

    One row per quote date with `quote_date`, `expire_date`, `dte`, `spot`,
    `forward`, `discount` and `atm_vol`.
    """
    rows = []
    for date, day in quotes.groupby("quote_date"):
        quotes_slice = select_slice(day, date, target_dte)
        smile = implied_volatility_surface(quotes_slice)
        rows.append(
            {
                "quote_date": date,
                "expire_date": smile["expire_date"].iloc[0],
                "dte": smile["dte"].iloc[0],
                "spot": quotes_slice["underlying_last"].iloc[0],
                "forward": smile["forward"].iloc[0],
                "discount": smile["discount"].iloc[0],
                "atm_vol": volatility_at(smile),
            }
        )
    return pd.DataFrame(rows)
