"""Realized volatility over the life of an option."""

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def realized_volatility(closes: pd.Series) -> float:
    """
    Annualized close-to-close volatility of a price series.

    sqrt(252 / n * sum(r**2)) over the n log returns, without subtracting the
    mean return. Missing closes (holidays) are dropped first, so a return
    across a holiday spans two days.
    """
    closes = closes.dropna()
    returns = np.log(closes / closes.shift(1)).dropna()
    return np.sqrt(TRADING_DAYS / len(returns) * (returns**2).sum())


def realized_volatility_series(table: pd.DataFrame, closes: pd.Series) -> pd.Series:
    """
    Realized volatility from `quote_date` to `expire_date` of each row.

    `table` is the output of `atm_volatility_series`, `closes` are daily
    closes indexed by date. Rows whose expiry lies past the last close get NaN.
    """
    last_close = closes.index.max()
    values = []
    for start, stop in zip(table["quote_date"], table["expire_date"]):
        if stop <= last_close:
            values.append(realized_volatility(closes.loc[start:stop]))
        else:
            values.append(np.nan)
    return pd.Series(values, index=table.index)
