"""Variance risk premium of 30-day ATM SPX calls in 2017.

For each trading day, takes the expiry closest to 30 days, reads its ATM
implied volatility and computes the realized volatility of the S&P 500 from
that day to the expiry. Then sells the ATM call at the implied volatility,
delta hedges it daily on the index closes until expiry and splits the P&L
into its gamma part, 1/2 Gamma F^2 (implied - realized variance).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from volatility_lab import (
    atm_volatility_series,
    load_quotes,
    realized_volatility_series,
)
from volatility_lab.data.market_data import load_reference_closes
from volatility_lab.hedging.delta_hedge import hedge_series

OPTIONS_DIR = Path("data/raw/spx_options")
CLOSES_CSV = Path("data/external/sp500_close_fred.csv")
SERIES_CSV = Path("data/processed/atm30_2017.csv")
TABLES_DIR = Path("results/tables")
FIGURES_DIR = Path("results/figures")


def plot_atm_volatility(table: pd.DataFrame) -> None:
    """ATM implied volatility and the index level over the year."""
    fig, (ax_vol, ax_spot) = plt.subplots(2, 1, sharex=True)
    ax_vol.plot(table["quote_date"], table["atm_vol"] * 100)
    ax_vol.set_ylabel("30-day ATM volatility (%)")
    ax_spot.plot(table["quote_date"], table["spot"])
    ax_spot.set_xlabel("Date")
    ax_spot.set_ylabel("Spot price")
    ax_vol.grid()
    ax_spot.grid()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_30-day_atm_volatility.png", dpi=300)
    plt.close(fig)


def plot_implied_vs_realized(table: pd.DataFrame) -> None:
    """Implied volatility on the sale date against the realized one to expiry."""
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(table["quote_date"], table["atm_vol"] * 100, label="implied (30-day ATM)")
    ax.plot(
        table["quote_date"],
        table["realized_vol"] * 100,
        label="realized (over the option's life)",
    )
    ax.set_xlabel("Sale date")
    ax.set_ylabel("Volatility (%)")
    ax.set_title("SPX 2017: implied volatility against what followed")
    ax.legend()
    ax.grid()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_implied_vs_realized.png", dpi=300)
    plt.close(fig)


def plot_hedge_pnl(table: pd.DataFrame) -> None:
    """Hedged P&L of each sold call against its gamma part and the VRP."""
    fig, (ax_time, ax_gamma, ax_vrp) = plt.subplots(
        1, 3, figsize=(13, 4), gridspec_kw={"width_ratios": [2, 1, 1]}
    )
    ax_time.bar(table["quote_date"], table["hedge_pnl"], width=1.0)
    ax_time.axhline(0, color="black", linewidth=0.8)
    ax_time.set_xlabel("Sale date")
    ax_time.set_ylabel("Hedged P&L at expiry (index points)")
    ax_time.set_title("Short 30-day ATM call, hedged daily")
    fig.autofmt_xdate()

    ax_gamma.scatter(table["gamma_pnl"], table["hedge_pnl"], s=8)
    lims = [
        table[["gamma_pnl", "hedge_pnl"]].min().min(),
        table[["gamma_pnl", "hedge_pnl"]].max().max(),
    ]
    ax_gamma.plot(lims, lims, color="black", linewidth=0.8)
    ax_gamma.set_xlabel("Gamma part (index points)")
    ax_gamma.set_ylabel("Hedged P&L (index points)")
    ax_gamma.set_title("P&L against its gamma part")

    ax_vrp.scatter(table["vrp"] * 100, table["hedge_pnl"], s=8)
    ax_vrp.axhline(0, color="black", linewidth=0.8)
    ax_vrp.axvline(0, color="black", linewidth=0.8)
    ax_vrp.set_xlabel("Implied minus realized variance (x100)")
    ax_vrp.set_ylabel("Hedged P&L (index points)")
    ax_vrp.set_title("P&L against the VRP")
    for ax in (ax_time, ax_gamma, ax_vrp):
        ax.grid()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_hedge_pnl.png", dpi=300)
    plt.close(fig)


def plot_cumulative_pnl(table: pd.DataFrame) -> None:
    """Running sum of the hedged P&L when one call is sold every day."""
    by_expiry = table.sort_values("expire_date")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(by_expiry["expire_date"], by_expiry["hedge_pnl"].cumsum())
    ax.set_xlabel("Expiry date")
    ax.set_ylabel("Cumulative hedged P&L (index points)")
    ax.set_title("Selling one 30-day ATM call a day in 2017")
    ax.grid()
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_cumulative_pnl.png", dpi=300)
    plt.close(fig)


def main() -> None:
    table = atm_volatility_series(load_quotes(OPTIONS_DIR))
    closes = load_reference_closes(CLOSES_CSV)
    table["realized_vol"] = realized_volatility_series(table, closes)
    table["vol_spread"] = table["atm_vol"] - table["realized_vol"]
    table["vrp"] = table["atm_vol"] ** 2 - table["realized_vol"] ** 2
    table = table.join(hedge_series(table, closes))
    table.to_csv(SERIES_CSV, index=False)

    # Options expiring after the last close have no realized volatility.
    covered = table.dropna(subset=["realized_vol"])
    summary = pd.DataFrame(
        {
            "days": [len(covered)],
            "mean_atm_vol": [covered["atm_vol"].mean()],
            "mean_realized_vol": [covered["realized_vol"].mean()],
            "mean_vol_spread": [covered["vol_spread"].mean()],
            "mean_vrp": [covered["vrp"].mean()],
            "share_implied_above": [(covered["vol_spread"] > 0).mean()],
            "mean_premium": [covered["premium"].mean()],
            "mean_hedge_pnl": [covered["hedge_pnl"].mean()],
            "std_hedge_pnl": [covered["hedge_pnl"].std()],
            "pnl_to_premium": [covered["hedge_pnl"].sum() / covered["premium"].sum()],
            "share_pnl_positive": [(covered["hedge_pnl"] > 0).mean()],
            "corr_pnl_gamma": [covered["hedge_pnl"].corr(covered["gamma_pnl"])],
            "corr_pnl_vrp": [covered["hedge_pnl"].corr(covered["vrp"])],
        }
    )
    summary.to_csv(TABLES_DIR / "006_vrp_summary.csv", index=False)
    print(summary.round(4).T.to_string(header=False))

    plot_atm_volatility(table)
    plot_implied_vs_realized(table)
    plot_hedge_pnl(covered)
    plot_cumulative_pnl(covered)


if __name__ == "__main__":
    main()
