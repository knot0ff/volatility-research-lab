"""Tests for the daily delta hedge of a short call."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab import black76_delta, black76_gamma, black76_price
from volatility_lab.hedging.delta_hedge import hedge_series, hedge_short_call

DATES = pd.bdate_range("2017-06-01", "2017-06-30")
T = (DATES[-1] - DATES[0]).days / 365
TIMES = (DATES - DATES[0]).days.to_numpy() / 365


def simulate(volatility: float, rng: np.random.Generator) -> pd.Series:
    """One lognormal path of closes in calendar time, without drift."""
    dt = np.diff(TIMES)
    steps = -0.5 * volatility**2 * dt + volatility * np.sqrt(dt) * rng.standard_normal(
        len(dt)
    )
    return pd.Series(2400 * np.exp(np.concatenate([[0.0], np.cumsum(steps)])), DATES)


def test_gamma_matches_a_finite_difference_of_delta() -> None:
    h = 0.01
    up = black76_delta(2430 + h, 2400.0, T, 0.1, 0.998, "call")
    down = black76_delta(2430 - h, 2400.0, T, 0.1, 0.998, "call")
    gamma = black76_gamma(2430.0, 2400.0, T, 0.1, 0.998)
    assert gamma == pytest.approx((up - down) / (2 * h), rel=1e-6)


def test_premium_is_the_black76_price() -> None:
    closes = pd.Series(2400.0, index=DATES)
    result = hedge_short_call(closes, 2400.0, 2400.0, T, 0.1, 0.998)
    assert result["premium"] == pytest.approx(
        black76_price(2400.0, 2400.0, T, 0.1, 0.998, "call")
    )


def test_a_frozen_forward_leaves_the_premium_with_interest() -> None:
    # No moves at all: the hedge never pays, the call expires at the money
    # and the seller keeps the premium grown at the implied rate.
    closes = pd.Series(2400.0, index=DATES)
    result = hedge_short_call(closes, 2400.0, 2400.0, T, 0.1, 0.998)
    assert result["hedge_pnl"] == pytest.approx(result["premium"] / 0.998)
    assert result["gamma_pnl"] > 0


def test_hedge_is_fair_when_realized_equals_implied_volatility() -> None:
    rng = np.random.default_rng(1)
    pnl = [
        hedge_short_call(simulate(0.1, rng), 2400.0, 2400.0, T, 0.1, 1.0)["hedge_pnl"]
        for _ in range(1000)
    ]
    assert abs(np.mean(pnl)) < 3 * np.std(pnl) / np.sqrt(len(pnl))


def test_hedge_pnl_follows_its_gamma_part() -> None:
    rng = np.random.default_rng(2)
    results = pd.DataFrame(
        [
            hedge_short_call(simulate(sigma, rng), 2400.0, 2400.0, T, 0.1, 1.0)
            for sigma in [0.05, 0.1, 0.2] * 100
        ]
    )
    assert results["hedge_pnl"].corr(results["gamma_pnl"]) > 0.9


def test_selling_below_realized_volatility_loses_money() -> None:
    rng = np.random.default_rng(3)
    pnl = [
        hedge_short_call(simulate(0.3, rng), 2400.0, 2400.0, T, 0.1, 1.0)["hedge_pnl"]
        for _ in range(300)
    ]
    assert np.mean(pnl) < 0


def test_hedge_series_has_one_row_per_sale_and_nan_past_the_data() -> None:
    closes = pd.Series(2400.0, index=DATES)
    table = pd.DataFrame(
        {
            "quote_date": [DATES[0], DATES[5]],
            "expire_date": [DATES[-1], DATES[-1] + pd.Timedelta(days=7)],
            "dte": [(DATES[-1] - DATES[0]).days, 36],
            "forward": [2400.0, 2400.0],
            "discount": [0.998, 0.998],
            "atm_vol": [0.1, 0.1],
        },
        index=[7, 8],
    )
    result = hedge_series(table, closes)
    assert result.index.tolist() == [7, 8]
    assert result.columns.tolist() == ["premium", "hedge_pnl", "gamma_pnl"]
    assert result.loc[7, "hedge_pnl"] == pytest.approx(result.loc[7, "premium"] / 0.998)
    assert result.loc[8].isna().all()
