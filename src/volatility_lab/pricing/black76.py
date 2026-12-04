"""Black-76 option prices and implied volatilities."""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def black76_price(forward, strike, maturity, volatility, discount, option_type):
    """
    Price a European option on a forward with the Black-76 formula.

    Parameters
    ----------
    forward : float
        Forward price F of the underlying to the expiry.
    strike : float
        Strike K.
    maturity : float
        Time to expiry T, in years.
    volatility : float
        Annualized volatility sigma; must be positive.
    discount : float
        Discount factor D to the expiry.
    option_type : str
        "call"; any other value prices a put.

    Returns
    -------
    float
        D [F N(d1) - K N(d2)] for a call and D [K N(-d2) - F N(-d1)] for a
        put, where d1 = [ln(F / K) + sigma**2 T / 2] / (sigma sqrt(T)) and
        d2 = d1 - sigma sqrt(T).
    """
    if option_type == "call":

        def call_price(F, K, T, sigma, D):
            d1 = (np.log(F / K) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)
            return D * (F * norm.cdf(d1) - K * norm.cdf(d2))

        return call_price(forward, strike, maturity, volatility, discount)
    else:

        def put_price(F, K, T, sigma, D):
            d1 = (np.log(F / K) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
            d2 = d1 - sigma * np.sqrt(T)
            return D * (K * norm.cdf(-d2) - F * norm.cdf(-d1))

        return put_price(forward, strike, maturity, volatility, discount)


def implied_volatility(forward, strike, maturity, discount, option_type, price):
    """
    Find the Black-76 volatility that reproduces an option price.

    The root of `black76_price(..., sigma, ...) - price` is found by Brent's
    method on sigma in [1e-6, 5].

    Parameters
    ----------
    forward, strike, maturity, discount, option_type
        As in `black76_price`.
    price : float
        Observed option price.

    Returns
    -------
    float
        Implied volatility, annualized.

    Raises
    ------
    ValueError
        If the price is not attained by any volatility in [1e-6, 5], for
        example a price at or below the discounted intrinsic value.
    """
    f = lambda sigma: (
        black76_price(forward, strike, maturity, sigma, discount, option_type) - price
    )
    return brentq(f, 1e-6, 5)


def implied_volatilities(df: pd.DataFrame) -> pd.Series:
    """
    Implied volatility of every row of a table of Black-76 inputs.

    Parameters
    ----------
    df : pd.DataFrame
        Columns `forward`, `strike`, `maturity`, `discount`, `option_type`,
        and `mid_price`, as returned by `black76_inputs`.

    Returns
    -------
    pd.Series
        Implied volatility of each row's `mid_price`, with the index of `df`.
    """
    values = [
        implied_volatility(F, K, T, D, typ, p)
        for F, K, T, D, typ, p in zip(
            df["forward"],
            df["strike"],
            df["maturity"],
            df["discount"],
            df["option_type"],
            df["mid_price"],
        )
    ]
    return pd.Series(values, index=df.index)
