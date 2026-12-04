"""Forward prices and discount factors from put-call parity."""

import numpy as np
import pandas as pd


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
    wide and their time value is small. `maturity` is dte / 365.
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
            "maturity": quotes_slice["dte"] / 365,
        }
    )
    otm_call = (results["option_type"] == "call") & (results["strike"] > F)
    otm_put = (results["option_type"] == "put") & (results["strike"] < F)
    return results[otm_call | otm_put]
