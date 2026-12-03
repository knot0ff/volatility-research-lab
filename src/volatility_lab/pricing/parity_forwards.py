"""Forward prices and discount factors implied by put-call parity."""

import numpy as np
import pandas as pd


def implied_forward_and_discount(df: pd.DataFrame) -> tuple[float, float]:
    """
    Estimate the forward price and discount factor from put-call parity.

    Put-call parity, C - P = D (F - K), is linear in the strike K. A
    least-squares line through C - P against K has slope -D and intercept D F.

    Parameters
    ----------
    df : pd.DataFrame
        Long-format quotes for one quote date and one expiry, with columns
        `strike`, `option_type` ("call" or "put"), and `mid_price`. Each
        strike may appear at most once per option type.

    Returns
    -------
    forward : float
        Implied forward price F, in index points.
    discount : float
        Implied discount factor D to the expiry.

    Notes
    -----
    Only strikes with both a call and a put quote are used, and every such
    strike has the same weight in the fit.
    """
    wide = df.pivot(index="strike", columns="option_type", values="mid_price")
    wide = wide.dropna()
    wide["c-p"] = wide["call"] - wide["put"]
    slope, intercept = np.polyfit(wide.index, wide["c-p"], deg=1)
    discount = -slope
    forward = intercept / discount
    return forward, discount
