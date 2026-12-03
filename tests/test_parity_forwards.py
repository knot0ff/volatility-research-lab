"""Tests for forward and discount estimation from put-call parity."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab.pricing.parity_forwards import implied_forward_and_discount

FORWARD = 2430.0
DISCOUNT = 0.9987
STRIKES = np.arange(2300.0, 2560.0, 10.0)


def make_slice(
    call_minus_put: np.ndarray, strikes: np.ndarray = STRIKES
) -> pd.DataFrame:
    """Long-format quotes whose call and put mids differ by `call_minus_put`."""
    puts = np.full_like(strikes, 20.0)
    calls = puts + call_minus_put
    return pd.DataFrame(
        {
            "strike": np.concatenate([strikes, strikes]),
            "option_type": ["call"] * len(strikes) + ["put"] * len(strikes),
            "mid_price": np.concatenate([calls, puts]),
        }
    )


def test_recovers_forward_and_discount_from_exact_parity() -> None:
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES))
    forward, discount = implied_forward_and_discount(quotes)
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_is_close_under_small_symmetric_noise() -> None:
    noise = np.where(np.arange(len(STRIKES)) % 2 == 0, 0.05, -0.05)
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES) + noise)
    forward, discount = implied_forward_and_discount(quotes)
    assert forward == pytest.approx(FORWARD, abs=0.05)
    assert discount == pytest.approx(DISCOUNT, abs=1e-3)


def test_ignores_strikes_without_both_option_types() -> None:
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES))
    lonely_put = pd.DataFrame(
        {"strike": [2600.0], "option_type": ["put"], "mid_price": [500.0]}
    )
    forward, discount = implied_forward_and_discount(
        pd.concat([quotes, lonely_put], ignore_index=True)
    )
    assert forward == pytest.approx(FORWARD)
    assert discount == pytest.approx(DISCOUNT)


def test_row_order_does_not_matter() -> None:
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES))
    shuffled = quotes.sample(frac=1.0, random_state=0)
    assert implied_forward_and_discount(shuffled) == pytest.approx(
        implied_forward_and_discount(quotes)
    )


def test_does_not_modify_input() -> None:
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES))
    before = quotes.copy()
    implied_forward_and_discount(quotes)
    pd.testing.assert_frame_equal(quotes, before)


def test_rejects_duplicate_strike_and_type() -> None:
    quotes = make_slice(DISCOUNT * (FORWARD - STRIKES))
    with pytest.raises(ValueError):
        implied_forward_and_discount(pd.concat([quotes, quotes.iloc[:1]]))
