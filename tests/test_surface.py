"""Tests for smile measures: volatility at k, ATM skew and the skew exponent."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab import atm_skew, skew_exponent, smile_summary, volatility_at


def make_smile(
    k: np.ndarray, iv: np.ndarray, maturity: float = 0.25, dte: float = 91.0
) -> pd.DataFrame:
    """One smile with the columns the smile measures read, in shuffled order."""
    order = np.random.default_rng(0).permutation(len(k))
    return pd.DataFrame(
        {"k": k[order], "iv": iv[order], "maturity": maturity, "dte": dte}
    )


K = np.linspace(-0.3, 0.1, 81)
LINEAR = make_smile(K, 0.15 - 0.8 * K)


def test_volatility_at_interpolates_between_strikes() -> None:
    smile = make_smile(np.array([-0.1, 0.0, 0.1]), np.array([0.20, 0.10, 0.12]))
    assert volatility_at(smile, -0.05) == pytest.approx(0.15)
    assert volatility_at(smile) == pytest.approx(0.10)


def test_volatility_at_is_nan_outside_the_strikes() -> None:
    assert np.isnan(volatility_at(LINEAR, 0.2))
    assert np.isnan(volatility_at(LINEAR, -0.5))
    assert volatility_at(LINEAR, 0.1) == pytest.approx(0.15 - 0.08)


def test_atm_skew_recovers_a_linear_slope() -> None:
    assert atm_skew(LINEAR) == pytest.approx(-0.8)


def test_atm_skew_ignores_curvature_outside_the_window() -> None:
    # Quadratic smile with slope -0.8 at k = 0; the window at c = 0.5 is
    # 0.5 * 0.15 * 0.5 = 0.0375 wide, where the curvature barely matters.
    smile = make_smile(K, 0.15 - 0.8 * K + 2.0 * K**2)
    assert atm_skew(smile) == pytest.approx(-0.8, abs=0.01)
    assert atm_skew(smile, c=4.0) < atm_skew(smile)


def test_atm_skew_window_shrinks_with_maturity() -> None:
    short = make_smile(K, 0.15 - 0.8 * K, maturity=1 / 365)
    assert np.isnan(atm_skew(short))
    assert atm_skew(short, c=20.0) == pytest.approx(-0.8)


def test_smile_summary_has_one_row_per_expiry() -> None:
    surface = pd.concat(
        [
            LINEAR.assign(quote_date="2017-06-01", expire_date="2017-08-31"),
            make_smile(K, 0.18 - 0.4 * K, maturity=1.0, dte=365).assign(
                quote_date="2017-06-01", expire_date="2018-06-01"
            ),
        ]
    )
    summary = smile_summary(surface)
    assert list(summary["dte"]) == [91.0, 365.0]
    assert summary["atm_vol"].to_numpy() == pytest.approx([0.15, 0.18])
    assert summary["atm_skew"].to_numpy() == pytest.approx([-0.8, -0.4])


def test_skew_exponent_recovers_a_power_law() -> None:
    dte = np.array([10.0, 30.0, 90.0, 270.0, 810.0])
    summary = pd.DataFrame({"dte": dte, "atm_skew": -2.0 * dte**-0.4})
    assert skew_exponent(summary) == pytest.approx(0.4)


def test_skew_exponent_skips_short_and_missing_rows() -> None:
    dte = np.array([5.0, 10.0, 30.0, 90.0, 270.0])
    skew = -2.0 * dte**-0.4
    skew[0] = -0.1
    skew[1] = np.nan
    summary = pd.DataFrame({"dte": dte, "atm_skew": skew})
    assert skew_exponent(summary, min_dte=10) == pytest.approx(0.4)
