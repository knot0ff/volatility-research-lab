"""Tests for loading OptionsDX option chain files."""

from pathlib import Path

import pandas as pd
import pytest

from volatility_lab.data.market_data import load_option_chain, load_option_dataset

# Header and rows in the OptionsDX layout: bracketed upper-case names and a
# space after each comma.
HEADER = "[QUOTE_DATE], [EXPIRE_DATE], [STRIKE], [C_BID], [C_ASK]"


def write_chain(path: Path, rows: list[str]) -> Path:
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
