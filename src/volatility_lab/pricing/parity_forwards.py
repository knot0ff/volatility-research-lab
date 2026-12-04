"""Forward prices and discount factors implied by put-call parity."""

import numpy as np
import pandas as pd


def implied_forward_and_discount(df: pd.DataFrame) -> tuple[float, float]:
    """
    Estimate the forward price and discount factor from put-call parity.

    Put-call parity, C - P = D (F - K), is linear in the strike K. A weighted
    least-squares line through C - P against K has slope -D and intercept D F.

    Parameters
    ----------
    df : pd.DataFrame
        Long-format quotes for one quote date and one expiry, with columns
        `strike`, `option_type` ("call" or "put"), `mid_price`, and
        `absolute_spread`. Each strike may appear at most once per option
        type.

    Returns
    -------
    forward : float
        Implied forward price F, in index points.
    discount : float
        Implied discount factor D to the expiry.

    Notes
    -----
    Only strikes with both a call and a put quote are used. The true price of
    each option is taken as uniform within its bid-ask spread L, so its
    mid-price has variance L**2 / 12. Call and put errors are taken as
    independent, so C - P at a strike has standard deviation

        sigma = sqrt(L_call**2 + L_put**2) / sqrt(12),

    and the fit weights each strike by 1 / sigma**2 (`np.polyfit` takes
    `w = 1 / sigma`, which it applies to unsquared residuals).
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
    Prepare the Black-76 inputs of the out-of-the-money options of one slice.

    The forward and the discount factor are fitted from put-call parity on the
    whole slice; only out-of-the-money options are kept: puts with a strike
    below the forward and calls with a strike above it.

    Parameters
    ----------
    quotes_slice : pd.DataFrame
        Long-format quotes for one quote date and one expiry, as accepted by
        `implied_forward_and_discount`, with the additional columns `bid`,
        `ask`, and `dte` (calendar days to expiry).

    Returns
    -------
    pd.DataFrame
        One row per out-of-the-money option, with the index of `quotes_slice`
        and columns `strike`, `option_type`, `forward`, `discount`, `bid`,
        `ask`, `mid_price`, and `maturity` (in years, dte / 365). A strike
        equal to the forward is dropped.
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
