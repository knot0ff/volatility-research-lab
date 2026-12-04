"""Tests for forward and discount estimation from put-call parity."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab.pricing.parity_forwards import implied_forward_and_discount

FORWARD = 2430.0
DISCOUNT = 0.9987
STRIKES = np.arange(2300.0, 2560.0, 10.0)
EXACT = DISCOUNT * (FORWARD - STRIKES)


def make_slice(
    call_minus_put: np.ndarray,
    strikes: np.ndarray = STRIKES,
    call_spread: float | np.ndarray = 0.4,
    put_spread: float | np.ndarray = 0.4,
) -> pd.DataFrame:
    """Long-format quotes whose call and put mids differ by `call_minus_put`."""
    n = len(strikes)
    puts = np.full(n, 20.0)
    calls = puts + call_minus_put
    return pd.DataFrame(
        {
            "strike": np.concatenate([strikes, strikes]),
            "option_type": ["call"] * n + ["put"] * n,
            "mid_price": np.concatenate([calls, puts]),
            "absolute_spread": np.concatenate(
                [np.broadcast_to(call_spread, n), np.broadcast_to(put_spread, n)]
            ),
        }
    )


def unweighted_fit(call_minus_put: np.ndarray) -> tuple[float, float]:
    """Forward and discount from an ordinary least-squares line."""
    slope, intercept = np.polyfit(STRIKES, call_minus_put, deg=1)
    return intercept / -slope, -slope


def test_recovers_forward_and_discount_from_exact_parity() -> None:
    forward, discount = implied_forward_and_discount(make_slice(EXACT))
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_is_close_under_small_symmetric_noise() -> None:
    noise = np.where(np.arange(len(STRIKES)) % 2 == 0, 0.05, -0.05)
    forward, discount = implied_forward_and_discount(make_slice(EXACT + noise))
    assert forward == pytest.approx(FORWARD, abs=0.05)
    assert discount == pytest.approx(DISCOUNT, abs=1e-3)


def test_equal_spreads_give_the_unweighted_fit() -> None:
    rng = np.random.default_rng(0)
    y = EXACT + rng.normal(0.0, 0.1, len(STRIKES))
    result = implied_forward_and_discount(make_slice(y))
    assert result == pytest.approx(unweighted_fit(y))


def test_scaling_all_spreads_does_not_change_the_fit() -> None:
    rng = np.random.default_rng(1)
    y = EXACT + rng.normal(0.0, 0.1, len(STRIKES))
    spreads = rng.uniform(0.1, 2.0, len(STRIKES))
    narrow = implied_forward_and_discount(
        make_slice(y, call_spread=spreads, put_spread=spreads / 2)
    )
    wide = implied_forward_and_discount(
        make_slice(y, call_spread=10 * spreads, put_spread=10 * spreads / 2)
    )
    assert narrow == pytest.approx(wide)


def test_wide_spread_outlier_has_little_influence() -> None:
    y = EXACT.copy()
    y[-1] += 5.0
    spreads = np.full(len(STRIKES), 0.2)
    spreads[-1] = 50.0
    forward, discount = implied_forward_and_discount(
        make_slice(y, call_spread=spreads, put_spread=spreads)
    )
    unweighted_forward, _ = unweighted_fit(y)
    assert abs(forward - FORWARD) < 0.01 * abs(unweighted_forward - FORWARD)
    assert discount == pytest.approx(DISCOUNT, abs=1e-5)


def test_put_spread_wider_than_call_spread_is_allowed() -> None:
    forward, discount = implied_forward_and_discount(
        make_slice(EXACT, call_spread=0.1, put_spread=1.5)
    )
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_ignores_strikes_without_both_option_types() -> None:
    lonely_put = pd.DataFrame(
        {
            "strike": [2600.0],
            "option_type": ["put"],
            "mid_price": [500.0],
            "absolute_spread": [0.5],
        }
    )
    quotes = pd.concat([make_slice(EXACT), lonely_put], ignore_index=True)
    forward, discount = implied_forward_and_discount(quotes)
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_row_order_does_not_matter() -> None:
    quotes = make_slice(EXACT, call_spread=np.linspace(0.1, 1.0, len(STRIKES)))
    shuffled = quotes.sample(frac=1.0, random_state=0)
    assert implied_forward_and_discount(shuffled) == pytest.approx(
        implied_forward_and_discount(quotes)
    )


def test_does_not_modify_input() -> None:
    quotes = make_slice(EXACT)
    before = quotes.copy()
    implied_forward_and_discount(quotes)
    pd.testing.assert_frame_equal(quotes, before)


def test_rejects_duplicate_strike_and_type() -> None:
    quotes = make_slice(EXACT)
    with pytest.raises(ValueError):
        implied_forward_and_discount(pd.concat([quotes, quotes.iloc[:1]]))
