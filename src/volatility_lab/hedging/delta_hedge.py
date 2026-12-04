"""
Daily delta hedging of a short call on observed index closes.

Adapted from the hedging-error study of the course project with N. Novikov,
where a Black-Scholes call was hedged on simulated paths. Here the option is
priced and hedged with Black-76 on the forward, along the real S&P 500 path.

The hedge instrument is the forward itself (in practice the ES future), so
the hedge ratio is the Black-76 delta D N(d1). The forward on each day is
taken from the spot with the carry of the sale date:
F_i = S_i (F_0 / S_0)^(tau_i / T), which equals the spot at expiry.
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
    P&L at expiry of selling one call and delta hedging it once a day.

    `closes` run from the sale date to the expiry date, indexed by date;
    `forward`, `discount` and `volatility` are the market values on the sale
    date and `maturity` is in years. The seller receives the Black-76 premium,
    holds `black76_delta` forwards each day, keeps cash at the rate implied by
    `discount` and pays the call's payoff at expiry.

    Returns the premium, the hedged P&L and its gamma part,
    1/2 * sum Gamma_i * (sigma**2 F_i**2 dt_i - dF_i**2), which is the
    variance risk premium earned along the path.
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
