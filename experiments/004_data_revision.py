"""Revision of the SPX option data: trading calendar and vendor spot.

Compares the quote dates of the OptionsDX files with the trading days of an
independent reference, the daily S&P 500 closes from FRED, and compares the
vendor's `underlying_last` with the reference close on each quote date.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from volatility_lab.data.market_data import (
    audit_trading_calendar,
    compare_spot_with_reference,
    load_option_dataset,
    load_reference_closes,
)

OPTIONS_DIR = Path("data/raw/spx_options")
REFERENCE_FILE = Path("data/external/sp500_close_fred.csv")
TABLES_DIR = Path("results/tables")
FIGURES_DIR = Path("results/figures")

# Threshold, in basis points, for reporting the share of large spot differences.
SPOT_THRESHOLD_BPS = 1.0

# Analysis


def calendar_table(missing: pd.DatetimeIndex, extra: pd.DatetimeIndex) -> pd.DataFrame:
    """
    Combine the calendar audit results into one table.

    Parameters
    ----------
    missing : pd.DatetimeIndex
        Trading days with no quotes.
    extra : pd.DatetimeIndex
        Quote dates that are not trading days.

    Returns
    -------
    pd.DataFrame
        One row per mismatched date, sorted by date, with columns `date` and
        `status` ("missing" or "extra"). Empty if the dates match.
    """
    df_missing = pd.DataFrame({"date": missing, "status": "missing"})
    df_extra = pd.DataFrame({"date": extra, "status": "extra"})
    return (
        pd.concat([df_missing, df_extra], ignore_index=True)
        .sort_values("date")
        .reset_index(drop=True)
    )


def summarize_spot_difference(comparison: pd.DataFrame) -> pd.DataFrame:
    """
    Summarize the vendor-minus-reference spot difference.

    Parameters
    ----------
    comparison : pd.DataFrame
        Output of `compare_spot_with_reference`.

    Returns
    -------
    pd.DataFrame
        Rows `diff_points` and `diff_bps`; columns `mean`, `std`, `min`,
        `median`, `max`, `days` (dates with a reference close), and
        `share_above_1bp`, the share of those dates with an absolute difference
        above `SPOT_THRESHOLD_BPS` (filled for `diff_bps` only).
    """
    stats = (
        comparison[["diff_points", "diff_bps"]]
        .agg(["mean", "std", "min", "median", "max", "count"])
        .T
    )
    stats = stats.rename(columns={"count": "days"})
    above = comparison["diff_bps"].dropna().abs() > SPOT_THRESHOLD_BPS
    stats.loc["diff_bps", "share_above_1bp"] = above.mean()
    return stats


# Visualization


def plot_spot_difference(comparison: pd.DataFrame, missing: pd.DatetimeIndex) -> None:
    """Plot the daily spot difference in basis points and its distribution."""
    diff = comparison["diff_bps"].dropna()
    fig, axes = plt.subplots(
        1, 2, figsize=(16, 5), gridspec_kw={"width_ratios": [3, 1]}
    )

    axes[0].plot(diff.index, diff, color="tab:blue", lw=1, marker=".", ms=3)
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].axhspan(
        -SPOT_THRESHOLD_BPS,
        SPOT_THRESHOLD_BPS,
        color="grey",
        alpha=0.15,
        label=f"+/-{SPOT_THRESHOLD_BPS:g} bp",
    )
    for i, date in enumerate(missing):
        axes[0].axvline(
            date,
            color="tab:red",
            ls="--",
            lw=1,
            label="Missing quote date" if i == 0 else None,
        )
    axes[0].set_xlabel("Quote date")
    axes[0].set_ylabel("Vendor spot - reference close (bp)")
    axes[0].legend(loc="upper left")
    axes[0].grid(alpha=0.2)

    axes[1].hist(diff, bins=30, orientation="horizontal", color="tab:blue", alpha=0.7)
    axes[1].axhline(diff.mean(), color="black", ls="--", lw=1, label="Mean")
    axes[1].set_xlabel("Days")
    axes[1].legend(loc="upper right")
    axes[1].grid(alpha=0.2)
    axes[1].sharey(axes[0])

    fig.suptitle("SPX Vendor Spot Against the S&P 500 Close (2017)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "004_spot_difference.png", dpi=300)
    plt.close(fig)


# Experiment execution


def main() -> None:
    """Audit the trading calendar and the vendor spot, and save tables and a figure."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # Inputs
    quotes = load_option_dataset(OPTIONS_DIR)
    closes = load_reference_closes(REFERENCE_FILE)
    trading_days = closes.dropna().index

    # Trading calendar
    missing, extra = audit_trading_calendar(quotes["quote_date"], trading_days)
    calendar = calendar_table(missing, extra)
    calendar.to_csv(TABLES_DIR / "004_calendar_audit.csv", index=False)

    # Vendor spot against the reference close
    comparison = compare_spot_with_reference(quotes, closes)
    comparison.to_csv(TABLES_DIR / "004_spot_vs_reference.csv")
    summary = summarize_spot_difference(comparison)
    summary.to_csv(TABLES_DIR / "004_spot_summary.csv")

    plot_spot_difference(comparison, missing)

    # Report
    bps = summary.loc["diff_bps"]
    print("\nTrading calendar")
    print(f"Reference trading days: {len(trading_days)}")
    print(f"Quote dates: {quotes['quote_date'].nunique()}")
    print(f"Missing quote dates: {[d.date().isoformat() for d in missing]}")
    print(f"Extra quote dates: {[d.date().isoformat() for d in extra]}")
    print("\nVendor spot minus reference close")
    print(f"Days compared: {int(bps['days'])}")
    print(f"Mean: {bps['mean']:.2f} bp, std: {bps['std']:.2f} bp")
    print(f"Range: {bps['min']:.2f} to {bps['max']:.2f} bp")
    print(f"Share above {SPOT_THRESHOLD_BPS:g} bp: {bps['share_above_1bp']:.1%}")


if __name__ == "__main__":
    main()
