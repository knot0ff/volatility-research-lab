"""Black-76 prices and implied volatilities."""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm


def black76_price(forward, strike, maturity, volatility, discount, option_type):
    """
    Black-76 price of a European call or put on the forward.

    `maturity` is in years and `volatility` is annualized. Any `option_type`
    other than "call" is priced as a put.
    """
    d1 = (np.log(forward / strike) + 0.5 * volatility**2 * maturity) / (
        volatility * np.sqrt(maturity)
    )
    d2 = d1 - volatility * np.sqrt(maturity)
    if option_type == "call":
        return discount * (forward * norm.cdf(d1) - strike * norm.cdf(d2))
    return discount * (strike * norm.cdf(-d2) - forward * norm.cdf(-d1))


def implied_volatility(forward, strike, maturity, discount, option_type, price):
    """
    Volatility at which `black76_price` equals `price`.

    Solved with Brent's method on [1e-6, 5]. Raises ValueError if the price
    is outside the range Black-76 can produce, e.g. below intrinsic value.
    """
    f = lambda sigma: (
        black76_price(forward, strike, maturity, sigma, discount, option_type) - price
    )
    return brentq(f, 1e-6, 5)


def implied_volatilities(df: pd.DataFrame) -> pd.Series:
    """Implied volatility of each row's mid price in a `black76_inputs` table."""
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
