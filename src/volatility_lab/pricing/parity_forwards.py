"""Forward prices and discount factors from put-call parity."""

import numpy as np
import pandas as pd

DAYS_PER_YEAR = 365
# Fewest strikes quoted on both sides for a parity fit.
MIN_PAIRS = 3


def count_pairs(quotes: pd.DataFrame) -> int:
    """Number of strikes that have both a call and a put quote."""
    types_per_strike = quotes.groupby("strike")["option_type"].nunique()
    return int((types_per_strike == 2).sum())


def implied_forward_and_discount(df: pd.DataFrame) -> tuple[float, float]:
    """
    Fit C - P = D (F - K) across strikes and return (F, D).

    `df` holds long-format quotes for one quote date and one expiry, with
    `strike`, `option_type`, `mid_price` and `absolute_spread`. Only strikes
    quoted on both sides are used.

    The line is fitted by weighted least squares: slope -D, intercept D F.
    Each mid is treated as uniform within its spread L, so the standard error
    of C - P is sqrt(L_call**2 + L_put**2) / sqrt(12). `np.polyfit` takes the
    inverse of this as `w`.
    """
    wide = df.pivot(
        index="strike",
        columns="option_type",
        values=["mid_price", "absolute_spread"],
    )
    wide = wide.dropna()
    c_minus_p = wide["mid_price"]["call"] - wide["mid_price"]["put"]
    sigma = np.sqrt(
        wide["absolute_spread"]["call"] ** 2 + wide["absolute_spread"]["put"] ** 2
    ) / np.sqrt(12)
    slope, intercept = np.polyfit(wide.index, c_minus_p, deg=1, w=1 / sigma)
    discount = -slope
    forward = intercept / discount
    return forward, discount


def black76_inputs(quotes_slice: pd.DataFrame) -> pd.DataFrame:
    """
    Black-76 inputs for the out-of-the-money options of one slice.

    F and D come from the parity fit on the whole slice. Puts below F and
    calls above F are kept; ITM quotes are dropped because their spreads are
    wide and their time value is small. `maturity` is dte in years.
    """
    F, D = implied_forward_and_discount(quotes_slice)

    results = pd.DataFrame(
        {
            "strike": quotes_slice["strike"],
            "option_type": quotes_slice["option_type"],
            "forward": F,
            "discount": D,
            "bid": quotes_slice["bid"],
            "ask": quotes_slice["ask"],
            "mid_price": quotes_slice["mid_price"],
            "maturity": quotes_slice["dte"] / DAYS_PER_YEAR,
        }
    )
    otm_call = (results["option_type"] == "call") & (results["strike"] > F)
    otm_put = (results["option_type"] == "put") & (results["strike"] < F)
    return results[otm_call | otm_put]


def parity_curve(quotes: pd.DataFrame) -> pd.DataFrame:
    """
    Parity fit for every quote date and expiry in a clean quote sample.

    Returns one row per slice with `quote_date`, `expire_date`, `dte`, `spot`,
    `n_pairs`, `forward`, `discount`, `rate` (continuous, per year) and
    `forward_premium_bps` (F / spot - 1). Slices with fewer than `MIN_PAIRS`
    pairs get NaN.
    """
    rows = []
    for (quote_date, expire_date), group in quotes.groupby(
        ["quote_date", "expire_date"]
    ):
        n_pairs = count_pairs(group)
        forward, discount = np.nan, np.nan
        if n_pairs >= MIN_PAIRS:
            forward, discount = implied_forward_and_discount(group)
        rows.append(
            {
                "quote_date": quote_date,
                "expire_date": expire_date,
                "dte": group["dte"].iloc[0],
                "spot": group["underlying_last"].iloc[0],
                "n_pairs": n_pairs,
                "forward": forward,
                "discount": discount,
            }
        )
    curve = pd.DataFrame(rows)
    years = curve["dte"] / DAYS_PER_YEAR
    curve["rate"] = -np.log(curve["discount"]) / years
    curve["forward_premium_bps"] = (curve["forward"] / curve["spot"] - 1) * 10**4
    return curve
