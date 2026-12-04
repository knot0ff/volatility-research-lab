"""Tests for loading OptionsDX option chain files."""

from pathlib import Path

import pandas as pd
import pytest

from volatility_lab.data.market_data import (
    audit_trading_calendar,
    compare_spot_with_reference,
    load_fed_target_range,
    load_option_chain,
    load_option_dataset,
    load_reference_closes,
)

# Header and rows in the OptionsDX layout: bracketed upper-case names and a
# space after each comma.
HEADER = "[QUOTE_DATE], [EXPIRE_DATE], [STRIKE], [C_BID], [C_ASK]"


def write_chain(path: Path, rows: list[str]) -> Path:
    """Write an OptionsDX-style file with the test header and `rows`."""
    path.write_text("\n".join([HEADER, *rows]) + "\n")
    return path


def test_chain_normalizes_column_names(tmp_path: Path) -> None:
    file = write_chain(
        tmp_path / "spx_eod_201701.txt",
        ["2017-01-03, 2017-01-20, 2250.000000, 10.100000, 10.400000"],
    )
    chain = load_option_chain(file)
    assert list(chain.columns) == [
        "quote_date",
        "expire_date",
        "strike",
        "c_bid",
        "c_ask",
    ]


def test_chain_parses_dates_and_numbers(tmp_path: Path) -> None:
    file = write_chain(
        tmp_path / "spx_eod_201701.txt",
        ["2017-01-03, 2017-01-20, 2250.000000, 10.100000, 10.400000"],
    )
    chain = load_option_chain(file)
    assert pd.api.types.is_datetime64_any_dtype(chain["quote_date"])
    assert pd.api.types.is_datetime64_any_dtype(chain["expire_date"])
    assert chain.loc[0, "quote_date"] == pd.Timestamp("2017-01-03")
    assert chain.loc[0, "strike"] == 2250.0
    assert chain.loc[0, "c_bid"] == 10.1


def test_chain_reads_empty_value_as_missing(tmp_path: Path) -> None:
    file = write_chain(
        tmp_path / "spx_eod_201701.txt",
        ["2017-01-03, 2017-01-20, 2250.000000, , 10.400000"],
    )
    chain = load_option_chain(file)
    assert pd.isna(chain.loc[0, "c_bid"])


def test_dataset_combines_matching_files_in_name_order(tmp_path: Path) -> None:
    write_chain(
        tmp_path / "spx_eod_201702.txt",
        ["2017-02-01, 2017-02-17, 2300.000000, 5.000000, 5.200000"],
    )
    write_chain(
        tmp_path / "spx_eod_201701.txt",
        [
            "2017-01-03, 2017-01-20, 2250.000000, 10.100000, 10.400000",
            "2017-01-04, 2017-01-20, 2275.000000, 8.000000, 8.300000",
        ],
    )
    dataset = load_option_dataset(tmp_path)
    assert list(dataset.index) == [0, 1, 2]
    assert list(dataset["strike"]) == [2250.0, 2275.0, 2300.0]


def test_dataset_ignores_files_that_do_not_match(tmp_path: Path) -> None:
    write_chain(
        tmp_path / "spx_eod_201701.txt",
        ["2017-01-03, 2017-01-20, 2250.000000, 10.100000, 10.400000"],
    )
    write_chain(
        tmp_path / "notes.txt",
        ["2017-01-03, 2017-01-20, 9999.000000, 1.000000, 1.100000"],
    )
    dataset = load_option_dataset(tmp_path)
    assert list(dataset["strike"]) == [2250.0]


def test_dataset_raises_when_no_files_match(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("not an option chain\n")
    with pytest.raises(FileNotFoundError):
        load_option_dataset(tmp_path)


# audit_trading_calendar


def test_calendar_finds_missing_and_extra_dates() -> None:
    reference = pd.DatetimeIndex(["2017-01-03", "2017-01-04", "2017-01-05"])
    quote_dates = pd.Series(
        pd.to_datetime(["2017-01-05", "2017-01-03", "2017-01-03", "2017-01-07"])
    )
    missing, extra = audit_trading_calendar(quote_dates, reference)
    pd.testing.assert_index_equal(missing, pd.DatetimeIndex(["2017-01-04"]))
    pd.testing.assert_index_equal(extra, pd.DatetimeIndex(["2017-01-07"]))


def test_calendar_is_empty_when_data_matches_reference() -> None:
    reference = pd.DatetimeIndex(["2017-01-03", "2017-01-04"])
    quote_dates = pd.Series(pd.to_datetime(["2017-01-04", "2017-01-03"]))
    missing, extra = audit_trading_calendar(quote_dates, reference)
    assert missing.empty
    assert extra.empty


def test_calendar_reports_gaps_at_period_edges() -> None:
    reference = pd.bdate_range("2017-01-02", "2017-01-06")
    quote_dates = pd.Series(pd.to_datetime(["2017-01-03", "2017-01-04"]))
    missing, _ = audit_trading_calendar(quote_dates, reference)
    expected = pd.DatetimeIndex(["2017-01-02", "2017-01-05", "2017-01-06"])
    pd.testing.assert_index_equal(missing, expected, check_names=False)


def test_calendar_ignores_time_of_day() -> None:
    reference = pd.DatetimeIndex(["2017-01-03"])
    quote_dates = pd.Series(pd.to_datetime(["2017-01-03 16:00"]))
    missing, extra = audit_trading_calendar(quote_dates, reference)
    assert missing.empty
    assert extra.empty


# load_reference_closes


def write_closes(path: Path, rows: list[str]) -> Path:
    """Write a FRED SP500 CSV with `rows`."""
    path.write_text("\n".join(["observation_date,SP500", *rows]) + "\n")
    return path


def test_closes_are_indexed_by_date(tmp_path: Path) -> None:
    file = write_closes(
        tmp_path / "closes.csv", ["2017-01-03,2257.83", "2017-01-04,2270.75"]
    )
    closes = load_reference_closes(file)
    assert isinstance(closes, pd.Series)
    assert closes.name == "reference_close"
    assert pd.api.types.is_datetime64_any_dtype(closes.index)
    assert pd.api.types.is_float_dtype(closes)
    assert closes.loc["2017-01-03"] == 2257.83
    assert closes.loc["2017-01-04"] == 2270.75


@pytest.mark.parametrize("empty", ["", "."], ids=["blank", "dot"])
def test_closes_mark_closed_days_as_missing(tmp_path: Path, empty: str) -> None:
    file = write_closes(
        tmp_path / "closes.csv",
        ["2017-01-13,2274.64", f"2017-01-16,{empty}", "2017-01-17,2267.89"],
    )
    closes = load_reference_closes(file)
    assert len(closes) == 3
    assert pd.isna(closes.loc["2017-01-16"])
    assert closes.notna().sum() == 2


def test_closes_give_trading_days_for_calendar_audit(tmp_path: Path) -> None:
    file = write_closes(
        tmp_path / "closes.csv",
        ["2017-01-13,2274.64", "2017-01-16,", "2017-01-17,2267.89"],
    )
    closes = load_reference_closes(file)
    trading_days = closes.dropna().index
    quote_dates = pd.Series(pd.to_datetime(["2017-01-13", "2017-01-13"]))
    missing, extra = audit_trading_calendar(quote_dates, trading_days)
    pd.testing.assert_index_equal(
        missing, pd.DatetimeIndex(["2017-01-17"]), check_names=False
    )
    assert extra.empty


# compare_spot_with_reference


def make_quotes(rows: list[tuple[str, float]]) -> pd.DataFrame:
    """Option rows with only the columns the spot comparison reads."""
    dates, spots = zip(*rows)
    return pd.DataFrame(
        {"quote_date": pd.to_datetime(list(dates)), "underlying_last": spots}
    )


def make_closes(rows: dict[str, float]) -> pd.Series:
    """Reference closes as returned by `load_reference_closes`."""
    return pd.Series(
        rows.values(), index=pd.to_datetime(list(rows)), name="reference_close"
    )


def test_spot_comparison_has_one_row_per_quote_date() -> None:
    quotes = make_quotes(
        [("2017-01-04", 2270.0), ("2017-01-03", 2257.44), ("2017-01-03", 2257.44)]
    )
    closes = make_closes({"2017-01-03": 2257.83, "2017-01-04": 2270.75})
    result = compare_spot_with_reference(quotes, closes)
    assert list(result.columns) == [
        "vendor_spot",
        "reference_close",
        "diff_points",
        "diff_bps",
    ]
    assert list(result.index) == list(pd.to_datetime(["2017-01-03", "2017-01-04"]))


def test_spot_comparison_values() -> None:
    quotes = make_quotes([("2017-01-03", 2257.44)])
    closes = make_closes({"2017-01-03": 2257.83})
    row = compare_spot_with_reference(quotes, closes).iloc[0]
    assert row["vendor_spot"] == 2257.44
    assert row["reference_close"] == 2257.83
    assert row["diff_points"] == pytest.approx(-0.39)
    assert row["diff_bps"] == pytest.approx((2257.44 / 2257.83 - 1) * 1e4)
    assert row["diff_bps"] == pytest.approx(-1.727, abs=1e-3)


def test_spot_comparison_is_zero_when_prices_match() -> None:
    quotes = make_quotes([("2017-01-03", 2257.83)])
    closes = make_closes({"2017-01-03": 2257.83})
    row = compare_spot_with_reference(quotes, closes).iloc[0]
    assert row["diff_points"] == 0.0
    assert row["diff_bps"] == 0.0


def test_spot_comparison_keeps_dates_without_reference() -> None:
    quotes = make_quotes([("2017-01-03", 2257.44), ("2017-01-04", 2270.0)])
    closes = make_closes({"2017-01-03": 2257.83, "2017-01-16": float("nan")})
    result = compare_spot_with_reference(quotes, closes)
    assert len(result) == 2
    assert pd.isna(result.loc["2017-01-04", "reference_close"])
    assert pd.isna(result.loc["2017-01-04", "diff_bps"])
    assert pd.Timestamp("2017-01-16") not in result.index


def test_spot_comparison_rejects_spot_that_varies_within_a_day() -> None:
    quotes = make_quotes(
        [("2017-01-03", 2257.44), ("2017-01-03", 2258.00), ("2017-01-04", 2270.0)]
    )
    closes = make_closes({"2017-01-03": 2257.83, "2017-01-04": 2270.75})
    with pytest.raises(ValueError, match="2017-01-03"):
        compare_spot_with_reference(quotes, closes)


def test_spot_comparison_allows_differences_within_tolerance() -> None:
    quotes = make_quotes([("2017-01-03", 2257.44), ("2017-01-03", 2257.44 + 1e-12)])
    closes = make_closes({"2017-01-03": 2257.83})
    result = compare_spot_with_reference(quotes, closes)
    assert len(result) == 1


# load_fed_target_range


def write_fred(path: Path, series: str, rows: list[str]) -> Path:
    """Write a FRED CSV for one series with `rows`."""
    path.write_text("\n".join([f"observation_date,{series}", *rows]) + "\n")
    return path


def test_fed_range_has_lower_and_upper_by_date(tmp_path: Path) -> None:
    lower = write_fred(
        tmp_path / "lower.csv", "DFEDTARL", ["2017-03-15,0.50", "2017-03-16,0.75"]
    )
    upper = write_fred(
        tmp_path / "upper.csv", "DFEDTARU", ["2017-03-15,0.75", "2017-03-16,1.00"]
    )
    target = load_fed_target_range(lower, upper)
    assert list(target.columns) == ["lower", "upper"]
    assert pd.api.types.is_datetime64_any_dtype(target.index)
    assert target.loc["2017-03-15"].tolist() == [0.50, 0.75]
    assert target.loc["2017-03-16"].tolist() == [0.75, 1.00]


def test_fed_range_reads_value_column_whatever_its_name(tmp_path: Path) -> None:
    lower = write_fred(tmp_path / "lower.csv", "ANY_NAME", ["2017-01-03,0.50"])
    upper = write_fred(tmp_path / "upper.csv", "OTHER", ["2017-01-03,0.75"])
    target = load_fed_target_range(lower, upper)
    assert target.loc["2017-01-03"].tolist() == [0.50, 0.75]


def test_fed_range_marks_dates_missing_from_one_file(tmp_path: Path) -> None:
    lower = write_fred(
        tmp_path / "lower.csv", "DFEDTARL", ["2017-01-03,0.50", "2017-01-04,."]
    )
    upper = write_fred(tmp_path / "upper.csv", "DFEDTARU", ["2017-01-03,0.75"])
    target = load_fed_target_range(lower, upper)
    assert len(target) == 2
    assert pd.isna(target.loc["2017-01-04", "lower"])
    assert pd.isna(target.loc["2017-01-04", "upper"])


def test_fed_range_rejects_swapped_files(tmp_path: Path) -> None:
    lower = write_fred(tmp_path / "lower.csv", "DFEDTARL", ["2017-01-03,0.50"])
    upper = write_fred(tmp_path / "upper.csv", "DFEDTARU", ["2017-01-03,0.75"])
    with pytest.raises(ValueError, match="2017-01-03"):
        load_fed_target_range(upper, lower)
