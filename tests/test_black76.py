"""Tests for Black-76 prices and implied volatilities."""

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from volatility_lab.pricing.black76 import (
    black76_delta,
    black76_price,
    implied_volatilities,
    implied_volatility,
)

FORWARD = 2430.0
DISCOUNT = 0.9987
MATURITY = 30 / 365
STRIKES = [2200.0, 2400.0, 2430.0, 2460.0, 2700.0]
VOLATILITIES = [0.05, 0.15, 0.4, 1.0]


def test_matches_a_textbook_value() -> None:
    # Hull, Options, Futures, and Other Derivatives: put on a futures price,
    # F = K = 20, r = 9%, T = 4 months, sigma = 25%, price about 1.12.
    discount = np.exp(-0.09 * 4 / 12)
    price = black76_price(20.0, 20.0, 4 / 12, 0.25, discount, "put")
    assert price == pytest.approx(1.12, abs=0.005)


def test_at_the_money_call_has_the_closed_form() -> None:
    sigma = 0.2
    expected = DISCOUNT * FORWARD * (2 * norm.cdf(0.5 * sigma * np.sqrt(MATURITY)) - 1)
    price = black76_price(FORWARD, FORWARD, MATURITY, sigma, DISCOUNT, "call")
    assert price == pytest.approx(expected)


@pytest.mark.parametrize("strike", STRIKES)
@pytest.mark.parametrize("sigma", VOLATILITIES)
def test_call_minus_put_satisfies_parity(strike: float, sigma: float) -> None:
    call = black76_price(FORWARD, strike, MATURITY, sigma, DISCOUNT, "call")
    put = black76_price(FORWARD, strike, MATURITY, sigma, DISCOUNT, "put")
    assert call - put == pytest.approx(DISCOUNT * (FORWARD - strike), abs=1e-8)


@pytest.mark.parametrize("strike", STRIKES)
def test_small_volatility_gives_the_discounted_intrinsic_value(strike: float) -> None:
    call = black76_price(FORWARD, strike, MATURITY, 1e-8, DISCOUNT, "call")
    put = black76_price(FORWARD, strike, MATURITY, 1e-8, DISCOUNT, "put")
    # At the money the time value is D F sigma sqrt(T / 2 pi), about 3e-6 here.
    assert call == pytest.approx(DISCOUNT * max(FORWARD - strike, 0.0), abs=1e-5)
    assert put == pytest.approx(DISCOUNT * max(strike - FORWARD, 0.0), abs=1e-5)


def test_large_volatility_approaches_the_upper_bounds() -> None:
    call = black76_price(FORWARD, 2400.0, MATURITY, 100.0, DISCOUNT, "call")
    put = black76_price(FORWARD, 2400.0, MATURITY, 100.0, DISCOUNT, "put")
    assert call == pytest.approx(DISCOUNT * FORWARD, rel=1e-6)
    assert put == pytest.approx(DISCOUNT * 2400.0, rel=1e-6)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_price_increases_with_volatility(option_type: str) -> None:
    prices = [
        black76_price(FORWARD, 2400.0, MATURITY, sigma, DISCOUNT, option_type)
        for sigma in np.linspace(0.01, 2.0, 50)
    ]
    assert np.all(np.diff(prices) > 0)


@pytest.mark.parametrize("strike", STRIKES)
@pytest.mark.parametrize("sigma", VOLATILITIES)
def test_implied_volatility_inverts_the_out_of_the_money_price(
    strike: float, sigma: float
) -> None:
    # Deep in-the-money prices at low volatility carry a time value below
    # floating-point resolution, so the inversion is checked on the
    # out-of-the-money option of each strike, as in the data pipeline.
    option_type = "call" if strike >= FORWARD else "put"
    price = black76_price(FORWARD, strike, MATURITY, sigma, DISCOUNT, option_type)
    result = implied_volatility(FORWARD, strike, MATURITY, DISCOUNT, option_type, price)
    assert result == pytest.approx(sigma, abs=1e-6)


@pytest.mark.parametrize("sigma", VOLATILITIES)
def test_implied_volatility_inverts_a_near_the_money_price_of_either_type(
    sigma: float,
) -> None:
    for option_type in ["call", "put"]:
        price = black76_price(FORWARD, 2400.0, MATURITY, sigma, DISCOUNT, option_type)
        result = implied_volatility(
            FORWARD, 2400.0, MATURITY, DISCOUNT, option_type, price
        )
        assert result == pytest.approx(sigma, abs=1e-6)


def test_price_below_intrinsic_value_raises() -> None:
    intrinsic = DISCOUNT * (FORWARD - 2400.0)
    with pytest.raises(ValueError):
        implied_volatility(FORWARD, 2400.0, MATURITY, DISCOUNT, "call", intrinsic - 1)


def test_implied_volatilities_follow_the_rows() -> None:
    sigmas = [0.25, 0.18, 0.12, 0.10]
    rows = [(2300.0, "put"), (2400.0, "put"), (2450.0, "call"), (2500.0, "call")]
    inputs = pd.DataFrame(
        {
            "strike": [k for k, _ in rows],
            "option_type": [t for _, t in rows],
            "forward": FORWARD,
            "discount": DISCOUNT,
            "maturity": MATURITY,
        },
        index=[10, 3, 7, 42],
    )
    inputs["mid_price"] = [
        black76_price(FORWARD, k, MATURITY, s, DISCOUNT, t)
        for (k, t), s in zip(rows, sigmas)
    ]
    result = implied_volatilities(inputs)
    assert list(result.index) == [10, 3, 7, 42]
    assert result.to_numpy() == pytest.approx(sigmas, abs=1e-6)


@pytest.mark.parametrize("strike", STRIKES)
@pytest.mark.parametrize("volatility", VOLATILITIES)
def test_delta_matches_a_finite_difference(volatility: float, strike: float) -> None:
    h = 0.01
    for option_type in ["call", "put"]:
        up = black76_price(
            FORWARD + h, strike, MATURITY, volatility, DISCOUNT, option_type
        )
        down = black76_price(
            FORWARD - h, strike, MATURITY, volatility, DISCOUNT, option_type
        )
        delta = black76_delta(
            FORWARD, strike, MATURITY, volatility, DISCOUNT, option_type
        )
        assert delta == pytest.approx((up - down) / (2 * h), abs=1e-6)


@pytest.mark.parametrize("strike", STRIKES)
def test_call_minus_put_delta_is_the_discount_factor(strike: float) -> None:
    call = black76_delta(FORWARD, strike, MATURITY, 0.15, DISCOUNT, "call")
    put = black76_delta(FORWARD, strike, MATURITY, 0.15, DISCOUNT, "put")
    assert call - put == pytest.approx(DISCOUNT)


def test_delta_limits_and_signs() -> None:
    deep_itm_call = black76_delta(FORWARD, 1000.0, MATURITY, 0.15, DISCOUNT, "call")
    deep_otm_call = black76_delta(FORWARD, 5000.0, MATURITY, 0.15, DISCOUNT, "call")
    deep_itm_put = black76_delta(FORWARD, 5000.0, MATURITY, 0.15, DISCOUNT, "put")
    assert deep_itm_call == pytest.approx(DISCOUNT)
    assert deep_otm_call == pytest.approx(0.0, abs=1e-12)
    assert deep_itm_put == pytest.approx(-DISCOUNT)
    assert black76_delta(FORWARD, 2430.0, MATURITY, 0.15, DISCOUNT, "put") < 0


def test_at_the_money_call_delta_is_just_above_half() -> None:
    expected = DISCOUNT * norm.cdf(0.5 * 0.08 * np.sqrt(MATURITY))
    delta = black76_delta(FORWARD, FORWARD, MATURITY, 0.08, DISCOUNT, "call")
    assert delta == pytest.approx(expected)
    assert DISCOUNT / 2 < delta < 0.51
