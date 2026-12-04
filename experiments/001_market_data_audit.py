"""Audit of raw SPX option chain files: coverage, duplicates, and quote quality."""

import pandas as pd

from volatility_lab.data.market_data import load_option_dataset


def audit_quotes(bid: pd.Series, ask: pd.Series) -> dict[str, int]:
    """
    Count missing, negative, zero, crossed, and locked bid-ask quotes.

    The categories overlap: a positive locked quote is counted both as locked
    and as positive ordered.
    """
    audit_results = {
        "missing quotes": (bid.isna() | ask.isna()).sum(),
        "negative bid": (bid < 0).sum(),
        "negative ask": (ask < 0).sum(),
        "crossed quotes": (bid > ask).sum(),
        "zero bids": (bid == 0).sum(),
        "zero asks": (ask == 0).sum(),
        "locked quotes": (bid == ask).sum(),
        "positive ordered quotes": ((0 < bid) & (bid <= ask)).sum(),
    }
    return audit_results


def dte_validation(dte: pd.Series) -> dict[str, int]:
    """Count negative, zero, and positive vendor-reported days to expiry."""
    dte_results = {
        "DTE <0": (dte < 0).sum(),
        "DTE=0": (dte == 0).sum(),
        "DTE>0": (dte > 0).sum(),
    }
    return dte_results


def main() -> None:
    """Print shape, coverage, duplicates and quote checks of the raw files."""
    df = load_option_dataset("data/raw/spx_options")

    print("Shape : ", df.shape)
    print("\nData Types:", df.dtypes)
    print("\nFirst few rows:")
    print(df.head())
    print("\nMissing values:")
    print(df.isna().sum())
    print("\nPercentage of missing values:")
    print((df.isna().mean() * 100).sort_values(ascending=False))
    print("\nUnique values in quote_date:")
    print(df["quote_date"].nunique())
    print("\nDate range:")
    print(df["quote_date"].min(), df["quote_date"].max())
    print("\nDuplicated rows:")
    print(df.duplicated().sum())
    print("\nMemory usage:")
    print(df.memory_usage(deep=True).sum() / 1024**2, "MiB")
    print("\nDuplicated contract keys")
    print(df.duplicated(subset=["quote_unixtime", "expire_unix", "strike"]).sum())

    call_quotes = audit_quotes(df["c_bid"], df["c_ask"])
    put_quotes = audit_quotes(df["p_bid"], df["p_ask"])

    cp_quotes = pd.DataFrame({"Call": call_quotes, "Put": put_quotes})
    print(cp_quotes)

    print("\nDTE descriptive statistics:", df["dte"].describe())
    print("\nDTE validation:", pd.DataFrame({"DTE": dte_validation(df["dte"])}))


if __name__ == "__main__":
    main()
