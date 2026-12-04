"""Tests for the preparation of Black-76 inputs from one option slice."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab.pricing.parity_forwards import (
    black76_inputs,
    implied_forward_and_discount,
)

FORWARD = 2430.0
DISCOUNT = 0.9987
DTE = 29.0
# Strikes sit 5 points off the forward grid, so none equals the fitted forward.
STRIKES = np.arange(2305.0, 2560.0, 10.0)

COLUMNS = [
    "strike",
    "option_type",
    "forward",
    "discount",
    "bid",
    "ask",
    "mid_price",
    "maturity",
]


def make_slice(strikes: np.ndarray = STRIKES, spread: float = 0.4) -> pd.DataFrame:
    """Long-format quotes that satisfy put-call parity exactly."""
    n = len(strikes)
    puts = np.full(n, 20.0) + np.arange(n)
    calls = puts + DISCOUNT * (FORWARD - strikes)
    mid = np.concatenate([calls, puts])
    return pd.DataFrame(
        {
            "strike": np.concatenate([strikes, strikes]),
            "option_type": ["call"] * n + ["put"] * n,
            "bid": mid - spread / 2,
            "ask": mid + spread / 2,
            "mid_price": mid,
            "absolute_spread": spread,
            "dte": DTE,
        }
    )


def test_keeps_one_out_of_the_money_option_per_strike() -> None:
    result = black76_inputs(make_slice())
    puts = result[result["option_type"] == "put"]
    calls = result[result["option_type"] == "call"]
    assert (puts["strike"] < FORWARD).all()
    assert (calls["strike"] > FORWARD).all()
    assert len(result) == len(STRIKES)
    assert result["strike"].is_unique


def test_returns_the_documented_columns() -> None:
    assert list(black76_inputs(make_slice()).columns) == COLUMNS


def test_forward_and_discount_come_from_the_parity_fit() -> None:
    quotes = make_slice()
    forward, discount = implied_forward_and_discount(quotes)
    result = black76_inputs(quotes)
    assert (result["forward"] == forward).all()
    assert (result["discount"] == discount).all()
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_maturity_is_dte_in_years() -> None:
    result = black76_inputs(make_slice())
    assert result["maturity"].to_numpy() == pytest.approx(DTE / 365)


def test_quotes_are_copied_from_the_matching_rows() -> None:
    quotes = make_slice()
    result = black76_inputs(quotes)
    assert result.index.isin(quotes.index).all()
    for column in ["strike", "option_type", "bid", "ask", "mid_price"]:
        pd.testing.assert_series_equal(result[column], quotes.loc[result.index, column])


def test_strike_with_only_an_in_the_money_quote_is_dropped() -> None:
    quotes = make_slice()
    deep_call = quotes.iloc[[0]].assign(strike=2000.0, mid_price=430.0)
    result = black76_inputs(pd.concat([quotes, deep_call], ignore_index=True))
    assert 2000.0 not in result["strike"].to_numpy()


def test_strike_with_only_an_out_of_the_money_quote_is_kept() -> None:
    quotes = make_slice()
    lonely_put = quotes[quotes["option_type"] == "put"].iloc[[0]].assign(strike=2000.0)
    result = black76_inputs(pd.concat([quotes, lonely_put], ignore_index=True))
    assert 2000.0 in result["strike"].to_numpy()


def test_does_not_modify_the_input() -> None:
    quotes = make_slice()
    before = quotes.copy()
    black76_inputs(quotes)
    pd.testing.assert_frame_equal(quotes, before)
