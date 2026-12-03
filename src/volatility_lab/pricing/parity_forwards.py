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
    wide["c-p"] = wide["mid_price"]["call"] - wide["mid_price"]["put"]
    wide["sigma"] = np.sqrt(
        wide["absolute_spread"]["call"] ** 2 + wide["absolute_spread"]["put"] ** 2
    ) / np.sqrt(12)
    slope, intercept = np.polyfit(wide.index, wide["c-p"], deg=1, w=1 / wide["sigma"])
    discount = -slope
    forward = intercept / discount
    return forward, discount
