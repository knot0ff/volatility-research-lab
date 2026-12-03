"""Empirical analysis of SPX market quote uncertainty."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from volatility_lab.data.market_data import load_option_dataset
from volatility_lab.data.option_quotes import (
    clean_quote_sample,
    compute_quote_features,
    prepare_quote_sample,
)

# Experiment parameters
MONEYNESS_BINS = np.linspace(-0.3, 0.3, 31)

DTE_BINS = np.unique(
    np.concatenate(([0], np.geomspace(1, 1100, 15).round().astype(int)))
)

FIGURES_DIR = Path("results/figures")
TABLES_DIR = Path("results/tables")

CALL_COLOR = "tab:blue"
PUT_COLOR = "tab:red"

# Empirical analysis


def analyze_spread_by_moneyness(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize relative spreads by option type and spot log-moneyness bin."""
    df = df.copy()
    df["moneyness_bin"] = pd.cut(df["log_moneyness"], bins=MONEYNESS_BINS, right=False)
    groups = df.groupby(["option_type", "moneyness_bin"], observed=True)[
        "relative_spread"
    ]
    results = groups.agg(
        observations="count",
        average="mean",
        median_spread="median",
        q25=lambda x: x.quantile(0.25),
        q75=lambda x: x.quantile(0.75),
        q90=lambda x: x.quantile(0.9),
    )
    results = results.reset_index()
    results["bin_mid"] = results["moneyness_bin"].apply(lambda x: x.mid)
    return results


def analyze_spread_by_maturity(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize relative spreads by option type and days-to-expiry bin."""
    df = df.copy()
    df["dte_bin"] = pd.cut(df["dte"], bins=DTE_BINS, right=False)
    groups = df.groupby(["option_type", "dte_bin"], observed=True)["relative_spread"]
    results = groups.agg(
        observations="count",
        average="mean",
        median_spread="median",
        q25=lambda x: x.quantile(0.25),
        q75=lambda x: x.quantile(0.75),
        q90=lambda x: x.quantile(0.9),
    )
    results = results.reset_index()
    results["bin_mid"] = results["dte_bin"].apply(
        lambda x: x.mid
    )  # arithmetic mid points
    return results


def analyze_spread_surface(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize relative spreads by option type, maturity bin, and moneyness bin."""
    df = df.copy()
    df["dte_bin"] = pd.cut(df["dte"], bins=DTE_BINS, right=False)
    df["moneyness_bin"] = pd.cut(df["log_moneyness"], bins=MONEYNESS_BINS, right=False)
    groups = df.groupby(["option_type", "dte_bin", "moneyness_bin"], observed=True)[
        "relative_spread"
    ]
    results = groups.agg(
        observations="count",
        average="mean",
        median_spread="median",
        q25=lambda x: x.quantile(0.25),
        q75=lambda x: x.quantile(0.75),
        q90=lambda x: x.quantile(0.9),
    )
    results = results.reset_index()
    results["moneyness_mid"] = results["moneyness_bin"].apply(lambda x: x.mid)
    results["dte_mid"] = results["dte_bin"].apply(
        lambda x: x.mid
    )  # arithmetic mid points
    return results


# Visualisation


def plot_spread_distributions(df: pd.DataFrame) -> None:
    """Plot absolute and relative spread histograms for calls and puts."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    calls = df.loc[df["option_type"] == "call"]
    puts = df.loc[df["option_type"] == "put"]
    absolute_bins = np.linspace(
        df["absolute_spread"].min(), df["absolute_spread"].max(), 101
    )
    relative_bins = np.linspace(
        df["relative_spread"].min() * 100, df["relative_spread"].max() * 100, 101
    )
    axes[0].hist(
        calls["absolute_spread"],
        bins=absolute_bins,
        density=True,
        alpha=0.5,
        color=CALL_COLOR,
        label="Call",
    )
    axes[0].hist(
        puts["absolute_spread"],
        bins=absolute_bins,
        density=True,
        alpha=0.5,
        color=PUT_COLOR,
        label="Put",
    )
    axes[1].hist(
        calls["relative_spread"] * 100,
        bins=relative_bins,
        density=True,
        alpha=0.5,
        color=CALL_COLOR,
        label="Call",
    )
    axes[1].hist(
        puts["relative_spread"] * 100,
        bins=relative_bins,
        density=True,
        alpha=0.5,
        color=PUT_COLOR,
        label="Put",
    )

    axes[0].axvline(
        calls["absolute_spread"].median(),
        color=CALL_COLOR,
        linestyle="--",
        label="Call median",
    )
    axes[0].axvline(
        puts["absolute_spread"].median(),
        color=PUT_COLOR,
        linestyle="--",
        label="Put median",
    )
    axes[1].axvline(
        calls["relative_spread"].median() * 100,
        color=CALL_COLOR,
        linestyle="--",
        label="Call median",
    )
    axes[1].axvline(
        puts["relative_spread"].median() * 100,
        color=PUT_COLOR,
        linestyle="--",
        label="Put median",
    )

    axes[0].set_xlabel("Absolute bid-ask spread (index points)")
    axes[0].set_ylabel("Density")
    axes[1].set_xlabel("Relative bid-ask spread (%)")
    axes[1].set_ylabel("Density")

    fig.suptitle("SPX Bid-Ask Spread Distributions (2017)")

    axes[0].legend()
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "003_spread_distributions.png", dpi=300)
    plt.close(fig)


def plot_spread_by_moneyness(stats: pd.DataFrame) -> None:
    """Plot conditional spread statistics by spot log-moneyness."""
    plt.figure(figsize=(10, 6))
    calls = stats.loc[stats["option_type"] == "call"].sort_values("bin_mid")
    puts = stats.loc[stats["option_type"] == "put"].sort_values("bin_mid")
    plt.plot(
        calls["bin_mid"],
        calls["median_spread"] * 100,
        color=CALL_COLOR,
        ls="-",
        label="Call median",
    )
    plt.plot(
        puts["bin_mid"],
        puts["median_spread"] * 100,
        color=PUT_COLOR,
        ls="-",
        label="Put median",
    )
    plt.fill_between(
        calls["bin_mid"],
        calls["q25"] * 100,
        calls["q75"] * 100,
        color=CALL_COLOR,
        alpha=0.15,
        label="Call IQR",
    )
    plt.fill_between(
        puts["bin_mid"],
        puts["q25"] * 100,
        puts["q75"] * 100,
        color=PUT_COLOR,
        alpha=0.15,
        label="Put IQR",
    )
    plt.axvline(x=0, color="black", ls="--", label="ATM")
    plt.xlabel("Spot log-moneyness")
    plt.ylabel("Relative bid-ask spread (%)")
    plt.title("SPX Bid-Ask Relative Spread by Moneyness (2017)")
    plt.legend()
    plt.grid(alpha=0.2)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "003_spread_by_moneyness.png", dpi=300)
    plt.close()


def plot_spread_by_maturity(stats: pd.DataFrame) -> None:
    """Plot conditional spread statistics by maturity."""
    plt.figure(figsize=(10, 6))
    calls = stats.loc[stats["option_type"] == "call"].sort_values("bin_mid")
    puts = stats.loc[stats["option_type"] == "put"].sort_values("bin_mid")
    plt.plot(
        calls["bin_mid"],
        calls["median_spread"] * 100,
        color=CALL_COLOR,
        ls="-",
        label="Call median",
    )
    plt.plot(
        puts["bin_mid"],
        puts["median_spread"] * 100,
        color=PUT_COLOR,
        ls="-",
        label="Put median",
    )
    plt.fill_between(
        calls["bin_mid"],
        calls["q25"] * 100,
        calls["q75"] * 100,
        color=CALL_COLOR,
        alpha=0.15,
        label="Call IQR",
    )
    plt.fill_between(
        puts["bin_mid"],
        puts["q25"] * 100,
        puts["q75"] * 100,
        color=PUT_COLOR,
        alpha=0.15,
        label="Put IQR",
    )
    plt.xscale("log")
    plt.xlabel("Time to expiration (days, log scale)")
    plt.ylabel("Relative bid-ask spread (%)")
    plt.title("SPX Relative Bid-Ask Spread by Maturity (2017)")
    plt.legend()
    plt.grid(alpha=0.2)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "003_spread_by_maturity.png", dpi=300)
    plt.close()


def plot_spread_surface(stats: pd.DataFrame) -> None:
    """Plot median relative spread heatmaps by maturity and moneyness."""
    calls = stats.loc[stats["option_type"] == "call"]
    puts = stats.loc[stats["option_type"] == "put"]
    call_matrix = calls.pivot(
        index="dte_bin", columns="moneyness_bin", values="median_spread"
    )
    put_matrix = puts.pivot(
        index="dte_bin", columns="moneyness_bin", values="median_spread"
    )
    call_matrix = call_matrix.sort_index(axis=0).sort_index(axis=1)
    put_matrix = put_matrix.sort_index(axis=0).sort_index(axis=1)
    call_matrix, put_matrix = call_matrix.align(put_matrix, join="outer")
    fig, axes = plt.subplots(
        1, 3, figsize=(18, 8), gridspec_kw={"width_ratios": [1, 1, 0.05]}
    )
    vmax = max(call_matrix.max().max(), put_matrix.max().max()) * 100
    sns.heatmap(
        call_matrix * 100, ax=axes[0], cmap="viridis", vmin=0, vmax=vmax, cbar=False
    )
    sns.heatmap(
        put_matrix * 100,
        ax=axes[1],
        cmap="viridis",
        vmin=0,
        vmax=vmax,
        cbar_ax=axes[2],
        cbar_kws={"label": "Median relative bid-ask spread (%)"},
    )
    axes[0].set_title("Call options")
    axes[1].set_title("Put options")
    for ax in axes[:2]:
        ax.set_xlabel("Spot log-moneyness")
        ax.set_ylabel("DTE interval (days)")
        ax.invert_yaxis()
        ax.tick_params("x", labelrotation=90)
        ax.tick_params("y", labelrotation=0)
    fig.suptitle(
        "SPX Relative Bid-Ask spread by Moneyness and Maturity - 2017", fontsize=15
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "003_spread_surface.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


# Experiment execution


def main() -> None:
    """Run the quote uncertainty analysis and write its tables and figures."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    df = load_option_dataset("data/raw/spx_options")

    prep_quote = prepare_quote_sample(df)
    filtered_quote, filter_report = clean_quote_sample(prep_quote)
    filter_report.to_csv(TABLES_DIR / "003_filter_report.csv", index=False)
    clean_quote = compute_quote_features(filtered_quote)
    feature_columns = [
        "mid_price",
        "absolute_spread",
        "relative_spread",
        "log_moneyness",
    ]
    descriptive_stats = clean_quote.groupby("option_type")[feature_columns].describe(
        percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
    )
    descriptive_stats.to_csv(TABLES_DIR / "003_descriptive_statistics.csv")
    moneyness_stats = analyze_spread_by_moneyness(clean_quote)
    moneyness_stats.to_csv(TABLES_DIR / "003_moneyness_statistics.csv", index=False)
    coverage_moneyness = moneyness_stats["observations"].sum() / len(clean_quote) * 100
    maturity_stats = analyze_spread_by_maturity(clean_quote)
    maturity_stats.to_csv(TABLES_DIR / "003_maturity_statistics.csv", index=False)
    coverage_maturity = maturity_stats["observations"].sum() / len(clean_quote) * 100
    surface_stats = analyze_spread_surface(clean_quote)
    surface_stats.to_csv(TABLES_DIR / "003_surface_statistics.csv", index=False)
    coverage_surface = surface_stats["observations"].sum() / len(clean_quote) * 100
    # Statistics
    print("\nSample characteristics")
    print(f"Raw option observations: {len(prep_quote):,}")
    print(f"Filtered option observations: {len(clean_quote):,}")
    print(f"Unique strikes: {clean_quote['strike'].nunique()}")
    print(f"Moneyness coverage: {coverage_moneyness:.2f}%")
    print(f"Maturity coverage: {coverage_maturity:.2f}%")
    print(f"Joint surface coverage: {coverage_surface:.2f}%")
    print(f"Non-empty surface cells: {len(surface_stats)}")
    # Visualization
    plot_spread_distributions(clean_quote)
    plot_spread_by_moneyness(moneyness_stats)
    plot_spread_by_maturity(maturity_stats)
    plot_spread_surface(surface_stats)


if __name__ == "__main__":
    main()
