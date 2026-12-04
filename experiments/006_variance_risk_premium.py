"""30-day ATM implied volatility of SPX in 2017 against the realized volatility.

For each trading day, takes the expiry closest to 30 days, reads its ATM
implied volatility and computes the realized volatility of the S&P 500 from
that day to the expiry. The gap between the two is the variance risk premium
earned by selling the option.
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


def main() -> None:
    table = atm_volatility_series(load_quotes(OPTIONS_DIR))
    closes = load_reference_closes(CLOSES_CSV)
    table["realized_vol"] = realized_volatility_series(table, closes)
    table["vol_spread"] = table["atm_vol"] - table["realized_vol"]
    table["vrp"] = table["atm_vol"] ** 2 - table["realized_vol"] ** 2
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
        }
    )
    summary.to_csv(TABLES_DIR / "006_vrp_summary.csv", index=False)
    print(summary.round(4).T.to_string(header=False))

    plot_atm_volatility(table)
    plot_implied_vs_realized(table)


if __name__ == "__main__":
    main()
