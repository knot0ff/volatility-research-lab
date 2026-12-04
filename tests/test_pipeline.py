"""Tests for the one-call helpers: loading, parity curve and the IV surface."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from volatility_lab import (
    atm_volatility_series,
    black76_price,
    implied_volatility_surface,
    load_quotes,
    parity_curve,
    select_slice,
)
from volatility_lab.pricing.parity_forwards import count_pairs

FORWARD = 2430.0
DISCOUNT = 0.998
SIGMA = 0.2
STRIKES = np.arange(2305.0, 2560.0, 10.0)
DATE = pd.Timestamp("2017-06-01")


def make_slice(dte: float, expiry: str, strikes: np.ndarray = STRIKES) -> pd.DataFrame:
    """Clean long-format quotes priced by Black-76 at a flat volatility."""
    rows = []
    for strike in strikes:
        for option_type in ["call", "put"]:
            mid = black76_price(
                FORWARD, strike, dte / 365, SIGMA, DISCOUNT, option_type
            )
            rows.append(
                {
                    "quote_date": DATE,
                    "expire_date": pd.Timestamp(expiry),
                    "dte": dte,
                    "strike": strike,
                    "option_type": option_type,
                    "underlying_last": 2420.0,
                    "bid": mid - 0.2,
                    "ask": mid + 0.2,
                    "mid_price": mid,
                    "absolute_spread": 0.4,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def quotes() -> pd.DataFrame:
    """Three slices of one date: 3, 30 and 90 days to expiry."""
    return pd.concat(
        [
            make_slice(3, "2017-06-04"),
            make_slice(30, "2017-07-01"),
            make_slice(90, "2017-08-30"),
        ],
        ignore_index=True,
    )


def test_count_pairs_ignores_one_sided_strikes(quotes: pd.DataFrame) -> None:
    one_slice = select_slice(quotes, DATE, 30)
    lonely = one_slice.iloc[[0]].assign(strike=1000.0)
    assert count_pairs(pd.concat([one_slice, lonely])) == len(STRIKES)


def test_select_slice_picks_the_closest_expiry(quotes: pd.DataFrame) -> None:
    chosen = select_slice(quotes, "2017-06-01", 40)
    assert chosen["expire_date"].unique().tolist() == [pd.Timestamp("2017-07-01")]


def test_parity_curve_has_one_row_per_slice(quotes: pd.DataFrame) -> None:
    curve = parity_curve(quotes)
    assert len(curve) == 3
    assert curve["forward"].to_numpy() == pytest.approx(FORWARD)
    assert curve["discount"].to_numpy() == pytest.approx(DISCOUNT)
    expected_rate = -np.log(DISCOUNT) / (curve["dte"] / 365)
    assert curve["rate"].to_numpy() == pytest.approx(expected_rate.to_numpy())


def test_parity_curve_leaves_thin_slices_empty() -> None:
    thin = make_slice(30, "2017-07-01", strikes=STRIKES[:2])
    curve = parity_curve(thin)
    assert curve["n_pairs"].tolist() == [2]
    assert curve["forward"].isna().all()


def test_surface_recovers_the_flat_volatility(quotes: pd.DataFrame) -> None:
    surface = implied_volatility_surface(quotes)
    assert surface["iv"].to_numpy() == pytest.approx(SIGMA, abs=1e-6)


def test_surface_skips_short_slices(quotes: pd.DataFrame) -> None:
    surface = implied_volatility_surface(quotes)
    assert sorted(surface["dte"].unique()) == [30, 90]
    assert len(implied_volatility_surface(quotes, min_dte=1)) > len(surface)


def test_surface_adds_log_moneyness_and_total_variance(quotes: pd.DataFrame) -> None:
    surface = implied_volatility_surface(quotes)
    k = np.log(surface["strike"] / surface["forward"])
    np.testing.assert_allclose(surface["k"], k)
    np.testing.assert_allclose(surface["w"], surface["iv"] ** 2 * surface["maturity"])
    assert ((surface["k"] < 0) == (surface["option_type"] == "put")).all()


def write_options_file(path: Path) -> Path:
    """One OptionsDX row: a call and a put on one strike, one valid side each."""
    header = (
        "[QUOTE_UNIXTIME], [QUOTE_DATE], [EXPIRE_DATE], [EXPIRE_UNIX], "
        "[UNDERLYING_LAST], [DTE], [STRIKE], [C_BID], [C_ASK], [P_BID], [P_ASK]"
    )
    row = (
        "1496347200, 2017-06-01, 2017-06-30, 1498852800, "
        "2430.0, 29.0, 2400.0, 40.0, 41.0, 0.0, 0.1"
    )
    path.write_text(header + "\n" + row + "\n")
    return path


def test_load_quotes_reads_a_file_and_cleans_it(tmp_path: Path) -> None:
    file = write_options_file(tmp_path / "spx_eod_201706.txt")
    quotes = load_quotes(file)
    assert quotes["option_type"].tolist() == ["call"]
    assert quotes["mid_price"].tolist() == [40.5]


def test_load_quotes_reads_a_folder(tmp_path: Path) -> None:
    write_options_file(tmp_path / "spx_eod_201706.txt")
    write_options_file(tmp_path / "spx_eod_201707.txt")
    assert len(load_quotes(tmp_path)) == 2


def test_atm_volatility_series_has_one_row_per_date(quotes: pd.DataFrame) -> None:
    next_day = pd.concat(
        [make_slice(29, "2017-07-01"), make_slice(89, "2017-08-30")]
    ).assign(quote_date=DATE + pd.Timedelta(days=1))
    series = atm_volatility_series(pd.concat([quotes, next_day]), target_dte=30)
    assert series["quote_date"].tolist() == [DATE, DATE + pd.Timedelta(days=1)]
    assert series["expire_date"].tolist() == [pd.Timestamp("2017-07-01")] * 2
    assert series["dte"].tolist() == [30, 29]
    assert series["spot"].tolist() == [2420.0, 2420.0]
    assert series["forward"].to_numpy() == pytest.approx(FORWARD)
    assert series["atm_vol"].to_numpy() == pytest.approx(SIGMA, abs=1e-4)
