"""Tests for realized volatility over an option's life."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab import realized_volatility, realized_volatility_series


def test_realized_volatility_by_hand() -> None:
    closes = pd.Series([100.0, 110.0, 99.0])
    expected = np.sqrt(252 / 2 * (np.log(1.1) ** 2 + np.log(0.9) ** 2))
    assert realized_volatility(closes) == pytest.approx(expected)


def test_realized_volatility_skips_holidays() -> None:
    with_holiday = pd.Series([100.0, 110.0, np.nan, 99.0])
    assert realized_volatility(with_holiday) == pytest.approx(
        realized_volatility(with_holiday.dropna())
    )


def test_realized_volatility_recovers_a_known_volatility() -> None:
    shocks = np.random.default_rng(0).standard_normal(10_000)
    closes = pd.Series(100 * np.exp(np.cumsum(0.2 / np.sqrt(252) * shocks)))
    assert realized_volatility(closes) == pytest.approx(0.2, rel=0.02)


def test_realized_volatility_series_uses_each_row_window() -> None:
    dates = pd.bdate_range("2017-06-01", periods=6)
    closes = pd.Series([100.0, 101.0, 99.0, 102.0, 102.0, 103.0], index=dates)
    table = pd.DataFrame(
        {
            "quote_date": [dates[0], dates[2], dates[3]],
            "expire_date": [dates[2], dates[5], dates[5] + pd.Timedelta(days=3)],
        },
        index=[10, 11, 12],
    )
    series = realized_volatility_series(table, closes)
    assert series.index.tolist() == [10, 11, 12]
    assert series[10] == pytest.approx(realized_volatility(closes.iloc[0:3]))
    assert series[11] == pytest.approx(realized_volatility(closes.iloc[2:6]))
    assert np.isnan(series[12])
