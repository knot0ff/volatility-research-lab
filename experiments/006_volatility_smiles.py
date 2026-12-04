"""Implied volatility smiles, ATM term structure and the decay of the ATM skew.

Builds the implied volatility surface on four dates of 2017, plots the smiles
and total variance of one date, the term structure at a few fixed k, and fits
the power law |ATM skew| ~ dte**(-alpha) on each date.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from volatility_lab import (
    implied_volatility_surface,
    load_quotes,
    select_slice,
    skew_exponent,
    smile_summary,
    volatility_at,
)

OPTIONS_DIR = Path("data/raw/spx_options")
TABLES_DIR = Path("results/tables")
FIGURES_DIR = Path("results/figures")

# First trading day of each quarter's last month, and the file it is in.
DATES = {
    "2017-03-01": "spx_eod_201703.txt",
    "2017-06-01": "spx_eod_201706.txt",
    "2017-09-01": "spx_eod_201709.txt",
    "2017-12-01": "spx_eod_201712.txt",
}
# Date used for the smile and term-structure figures.
MAIN_DATE = "2017-06-01"
# Target maturities, in days, of the smiles shown.
SMILE_DTES = [7, 30, 60, 197, 365, 548]
# Log-moneyness levels of the term-structure curves.
TERM_K = [-0.1, 0.0, 0.05]
# The skew law is also fitted without the shortest, noisiest maturities.
LONG_DTE = 30


def build_surfaces() -> pd.DataFrame:
    """Implied volatility surface of every date in `DATES`."""
    parts = []
    for date, file in DATES.items():
        quotes = load_quotes(OPTIONS_DIR / file)
        quotes = quotes[quotes["quote_date"] == date]
        parts.append(implied_volatility_surface(quotes))
    return pd.concat(parts, ignore_index=True)


def term_structure(day: pd.DataFrame) -> pd.DataFrame:
    """Implied volatility at each k of `TERM_K`, one row per expiry."""
    rows = []
    for _, smile in day.groupby("expire_date"):
        row = {"dte": smile["dte"].iloc[0]}
        for k in TERM_K:
            row[f"k={k}"] = volatility_at(smile, k)
        rows.append(row)
    return pd.DataFrame(rows)


def exponent_table(summary: pd.DataFrame) -> pd.DataFrame:
    """Skew exponent on each date, over all maturities and over dte >= 30."""
    rows = []
    for date, day in summary.groupby("quote_date"):
        rows.append(
            {
                "quote_date": date,
                "expiries": int(day["atm_skew"].notna().sum()),
                "alpha_all": skew_exponent(day),
                f"alpha_dte_{LONG_DTE}": skew_exponent(day, min_dte=LONG_DTE),
            }
        )
    return pd.DataFrame(rows)


# Figures


def plot_smiles(day: pd.DataFrame) -> None:
    """Smiles and total variance of one date for a few maturities."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    for target in SMILE_DTES:
        smile = select_slice(day, MAIN_DATE, target).sort_values("k")
        label = f"{smile['dte'].iloc[0]:.0f} days"
        axes[0].plot(smile["k"], smile["iv"], label=label)
        axes[1].plot(smile["k"], smile["w"], label=label)
    axes[0].set_ylabel("Implied volatility")
    axes[1].set_ylabel("Total variance w = iv^2 T")
    axes[1].set_ylim(0, 0.06)
    for ax in axes:
        ax.set_xlim(-0.3, 0.15)
        ax.set_xlabel("Log-moneyness k = ln(K/F)")
        ax.grid(alpha=0.2)
        ax.legend()
    fig.suptitle(f"SPX Implied Volatility Smiles, {MAIN_DATE}")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_smiles.png", dpi=300)
    plt.close(fig)


def plot_term_structure(terms: pd.DataFrame) -> None:
    """Implied volatility against maturity at fixed log-moneyness."""
    fig, ax = plt.subplots(figsize=(10, 6))
    for k in TERM_K:
        ax.plot(terms["dte"], terms[f"k={k}"], marker=".", label=f"k = {k}")
    ax.set_xscale("log")
    ax.set_xlabel("Days to expiry (log scale)")
    ax.set_ylabel("Implied volatility")
    ax.set_title(f"SPX Implied Volatility Term Structure, {MAIN_DATE}")
    ax.legend()
    ax.grid(alpha=0.2, which="both")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_term_structure.png", dpi=300)
    plt.close(fig)


def plot_skew_decay(summary: pd.DataFrame, exponents: pd.DataFrame) -> None:
    """|ATM skew| against maturity on each date, with the fitted power law."""
    fig, ax = plt.subplots(figsize=(10, 6))
    alphas = exponents.set_index("quote_date")["alpha_all"]
    for date, day in summary.groupby("quote_date"):
        day = day[day["atm_skew"] < 0]
        dte, skew = day["dte"].to_numpy(), -day["atm_skew"].to_numpy()
        slope, intercept = np.polyfit(np.log(dte), np.log(skew), deg=1)
        line = ax.loglog(dte, skew, marker=".", ls="none")[0]
        ax.loglog(
            dte,
            np.exp(intercept) * dte**slope,
            color=line.get_color(),
            ls="--",
            lw=1,
            label=f"{date.date()}: alpha = {alphas[date]:.2f}",
        )
    ax.set_xlabel("Days to expiry")
    ax.set_ylabel("|d iv / dk| at k = 0")
    ax.set_title("Decay of the SPX ATM Skew (2017)")
    ax.legend()
    ax.grid(alpha=0.2, which="both")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_skew_decay.png", dpi=300)
    plt.close(fig)


def main() -> None:
    """Build the surfaces, save the tables and figures, and print the exponents."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    surface = build_surfaces()
    summary = smile_summary(surface)
    summary.to_csv(TABLES_DIR / "006_smile_summary.csv", index=False)
    exponents = exponent_table(summary)
    exponents.to_csv(TABLES_DIR / "006_skew_exponents.csv", index=False)

    day = surface[surface["quote_date"] == MAIN_DATE]
    terms = term_structure(day)
    terms.to_csv(TABLES_DIR / "006_term_structure.csv", index=False)

    plot_smiles(day)
    plot_term_structure(terms)
    plot_skew_decay(summary, exponents)

    print(f"Options in the surfaces: {len(surface):,}")
    print("\nSkew exponent alpha, |skew| ~ dte^(-alpha):")
    print(exponents.to_string(index=False, float_format="{:.3f}".format))


if __name__ == "__main__":
    main()
