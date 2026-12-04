"""
Daily delta hedge of a short call on real index closes.

Based on the hedging-error code from our course project with N. Novikov,
rewritten for Black-76: the hedge is held in forwards, and the forward on each
day is the spot times the carry of the sale date.
"""

import numpy as np
import pandas as pd

from volatility_lab.pricing.black76 import black76_delta, black76_gamma, black76_price

DAYS_PER_YEAR = 365


def hedge_short_call(
    closes: pd.Series,
    forward: float,
    strike: float,
    maturity: float,
    volatility: float,
    discount: float,
) -> dict:
    """
    Sell one call at `volatility` and delta hedge it daily until expiry.

    `closes` are the index closes from the sale date to expiry. Returns the
    premium, the P&L at expiry and its gamma part,
    1/2 sum Gamma (sigma^2 F^2 dt - dF^2).
    """
    closes = closes.dropna()
    spot = closes.to_numpy()
    t = (closes.index - closes.index[0]).days.to_numpy() / DAYS_PER_YEAR
    tau = maturity - t
    rate = -np.log(discount) / maturity
    carry = np.log(forward / spot[0]) / maturity
    forwards = spot * np.exp(carry * tau)

    premium = black76_price(forward, strike, maturity, volatility, discount, "call")
    cash = premium
    gamma_pnl = 0.0
    for i in range(len(spot) - 1):
        dt = t[i + 1] - t[i]
        dF = forwards[i + 1] - forwards[i]
        discount_i = np.exp(-rate * tau[i])
        delta = black76_delta(
            forwards[i], strike, tau[i], volatility, discount_i, "call"
        )
        gamma = black76_gamma(forwards[i], strike, tau[i], volatility, discount_i)
        cash = cash * np.exp(rate * dt) + delta * dF
        gamma_pnl += 0.5 * gamma * (volatility**2 * forwards[i] ** 2 * dt - dF**2)

    payoff = max(spot[-1] - strike, 0.0)
    return {"premium": premium, "hedge_pnl": cash - payoff, "gamma_pnl": gamma_pnl}


def hedge_series(table: pd.DataFrame, closes: pd.Series) -> pd.DataFrame:
    """
    Hedged P&L of selling the ATM call of each row of `atm_volatility_series`.

    The strike is the forward of the sale date, the volatility `atm_vol`.
    Rows whose expiry lies past the last close get NaN.
    """
    last_close = closes.index.max()
    rows = []
    for row in table.itertuples():
        if row.expire_date > last_close:
            rows.append({"premium": np.nan, "hedge_pnl": np.nan, "gamma_pnl": np.nan})
            continue
        rows.append(
            hedge_short_call(
                closes.loc[row.quote_date : row.expire_date],
                forward=row.forward,
                strike=row.forward,
                maturity=row.dte / DAYS_PER_YEAR,
                volatility=row.atm_vol,
                discount=row.discount,
            )
        )
    return pd.DataFrame(rows, index=table.index)
