"""Tests for option quote normalization, filtering, and features."""

import numpy as np
import pandas as pd
import pytest

from volatility_lab.data.option_quotes import (
    QUOTE_RULES,
    build_quote_sample,
    clean_quote_sample,
    compute_quote_features,
    prepare_quote_sample,
)

# One wide row per case. Every put quote is valid (bid 1.00, ask 1.10), so a
# put is removed only by rules on shared columns: dte, strike, and spot.
#
# case  defect                         call removed by  put removed by
# A     none                           kept             kept
# B     call bid = 0                   bid > 0          kept
# C     call bid = 0 and dte = 0       dte > 0          dte > 0
# D     dte = 0                        dte > 0          dte > 0
# E     call bid = ask                 spread > 0       kept
# F     call bid is NaN                finite values    kept
# G     call ask is infinite           finite values    kept
# H     strike = 0                     strike > 0       strike > 0
# I     spot = 0                       spot > 0         spot > 0
CASES = ["A", "B", "C", "D", "E", "F", "G", "H", "I"]
N_CASES = len(CASES)

# Long-format index: calls are 0..8 and puts are 9..17, in case order.
CALL = {case: i for i, case in enumerate(CASES)}
PUT = {case: i + N_CASES for i, case in enumerate(CASES)}

EXPECTED_KEPT = [CALL["A"]] + [PUT[c] for c in ["A", "B", "E", "F", "G"]]

EXPECTED_REPORT = pd.DataFrame(
    {
        "rule": [
            "finite values",
            "dte > 0",
            "bid > 0",
            "spread > 0",
            "strike > 0",
            "spot > 0",
        ],
        "removed": [2, 4, 1, 1, 2, 2],
        "remaining": [16, 12, 11, 10, 8, 6],
    }
)


@pytest.fixture
def wide_chain() -> pd.DataFrame:
    """Wide OptionsDX-style rows for cases A to I."""
    quote_date = pd.Timestamp("2017-01-03")
    expire_date = pd.Timestamp("2017-01-13")
    return pd.DataFrame(
        {
            "quote_unixtime": 1483477200,
            "expire_unix": 1484341200,
            "quote_date": quote_date,
            "expire_date": expire_date,
            "underlying_last": [100.0] * 8 + [0.0],
            "strike": [100.0] * 7 + [0.0, 100.0],
            "dte": [10.0, 10.0, 0.0, 0.0, 10.0, 10.0, 10.0, 10.0, 10.0],
            "c_bid": [1.00, 0.00, 0.00, 2.00, 1.00, np.nan, 1.00, 1.00, 1.00],
            "c_ask": [1.20, 0.05, 0.05, 2.20, 1.00, 1.20, np.inf, 1.20, 1.20],
            "p_bid": 1.00,
            "p_ask": 1.10,
        },
        index=CASES,
    )


@pytest.fixture
def long_quotes(wide_chain: pd.DataFrame) -> pd.DataFrame:
    """Cases A to I in long format."""
    return prepare_quote_sample(wide_chain)


# prepare_quote_sample


def test_prepare_doubles_rows_calls_first(long_quotes: pd.DataFrame) -> None:
    assert len(long_quotes) == 2 * N_CASES
    assert list(long_quotes.index) == list(range(2 * N_CASES))
    assert (long_quotes.loc[list(CALL.values()), "option_type"] == "call").all()
    assert (long_quotes.loc[list(PUT.values()), "option_type"] == "put").all()


def test_prepare_takes_quotes_from_matching_side(
    wide_chain: pd.DataFrame, long_quotes: pd.DataFrame
) -> None:
    calls = long_quotes.loc[list(CALL.values())]
    puts = long_quotes.loc[list(PUT.values())]
    np.testing.assert_array_equal(calls["bid"], wide_chain["c_bid"])
    np.testing.assert_array_equal(calls["ask"], wide_chain["c_ask"])
    np.testing.assert_array_equal(puts["bid"], wide_chain["p_bid"])
    np.testing.assert_array_equal(puts["ask"], wide_chain["p_ask"])


@pytest.mark.parametrize(
    "column",
    [
        "strike",
        "underlying_last",
        "dte",
        "quote_unixtime",
        "expire_unix",
        "quote_date",
        "expire_date",
    ],
)
def test_prepare_copies_shared_columns_to_both_sides(
    wide_chain: pd.DataFrame, long_quotes: pd.DataFrame, column: str
) -> None:
    expected = np.concatenate([wide_chain[column], wide_chain[column]])
    np.testing.assert_array_equal(long_quotes[column], expected)


# clean_quote_sample


def test_clean_keeps_expected_rows(long_quotes: pd.DataFrame) -> None:
    quotes, _ = clean_quote_sample(long_quotes)
    assert sorted(quotes.index) == EXPECTED_KEPT


def test_clean_report_counts_each_removal_once(long_quotes: pd.DataFrame) -> None:
    _, report = clean_quote_sample(long_quotes)
    pd.testing.assert_frame_equal(report, EXPECTED_REPORT)
    assert report["removed"].sum() == len(long_quotes) - len(EXPECTED_KEPT)


def test_clean_final_sample_does_not_depend_on_rule_order(
    long_quotes: pd.DataFrame,
) -> None:
    reversed_rules = dict(reversed(list(QUOTE_RULES.items())))
    quotes, report = clean_quote_sample(long_quotes, rules=reversed_rules)
    assert sorted(quotes.index) == EXPECTED_KEPT
    assert report["removed"].sum() == len(long_quotes) - len(EXPECTED_KEPT)
    assert list(report["rule"]) == list(reversed_rules)


def test_clean_keeps_quote_values_unchanged(long_quotes: pd.DataFrame) -> None:
    quotes, _ = clean_quote_sample(long_quotes)
    pd.testing.assert_frame_equal(quotes, long_quotes.loc[quotes.index])


def test_clean_does_not_modify_input(long_quotes: pd.DataFrame) -> None:
    before = long_quotes.copy()
    clean_quote_sample(long_quotes)
    pd.testing.assert_frame_equal(long_quotes, before)


def test_clean_accepts_custom_rules(long_quotes: pd.DataFrame) -> None:
    rules = {"call only": lambda x: x["option_type"] == "call"}
    quotes, report = clean_quote_sample(long_quotes, rules=rules)
    assert sorted(quotes.index) == list(CALL.values())
    assert report.to_dict("records") == [
        {"rule": "call only", "removed": N_CASES, "remaining": N_CASES}
    ]


def test_rules_return_one_boolean_per_row(long_quotes: pd.DataFrame) -> None:
    for name, rule in QUOTE_RULES.items():
        mask = rule(long_quotes)
        assert isinstance(mask, pd.Series), name
        assert mask.dtype == bool, name
        assert mask.index.equals(long_quotes.index), name


# compute_quote_features


def test_features_match_hand_computed_values() -> None:
    quotes = pd.DataFrame(
        {"bid": [1.0, 4.0], "ask": [1.2, 6.0], "strike": [110.0, 90.0]}
    ).assign(underlying_last=100.0)
    features = compute_quote_features(quotes)
    np.testing.assert_allclose(features["mid_price"], [1.1, 5.0])
    np.testing.assert_allclose(features["absolute_spread"], [0.2, 2.0])
    np.testing.assert_allclose(features["relative_spread"], [0.2 / 1.1, 0.4])
    np.testing.assert_allclose(features["log_moneyness"], [np.log(1.1), np.log(0.9)])


def test_features_do_not_modify_input() -> None:
    quotes = pd.DataFrame(
        {"bid": [1.0], "ask": [1.2], "strike": [100.0], "underlying_last": [100.0]}
    )
    before = quotes.copy()
    compute_quote_features(quotes)
    pd.testing.assert_frame_equal(quotes, before)


# build_quote_sample


def test_build_matches_the_three_steps(wide_chain: pd.DataFrame) -> None:
    quotes, report = build_quote_sample(wide_chain)
    expected, expected_report = clean_quote_sample(prepare_quote_sample(wide_chain))
    pd.testing.assert_frame_equal(quotes, compute_quote_features(expected))
    pd.testing.assert_frame_equal(report, expected_report)
