"""Daily 30-day ATM implied volatility of SPX in 2017, the first step of the VRP study."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from volatility_lab.data.option_quotes import load_quotes
from volatility_lab.pricing.surface import atm_volatility_series

DATA_DIR = Path("data/raw/spx_options")
FIGURES_DIR = Path("results/figures")
DATA_CSV = Path("data/processed/atm30_2017.csv")


def plot_atm_vol_quote_days(file_path: str | Path) -> None:
    fig, (ax_vol, ax_spot) = plt.subplots(2, 1, sharex=True)
    df = pd.read_csv(file_path, parse_dates=["quote_date"])
    ax_vol.plot(df["quote_date"], df["atm_vol"] * 100)
    ax_vol.set_ylabel("30-day ATM volatility (%)")
    ax_spot.plot(df["quote_date"], df["spot"])
    ax_spot.set_xlabel("Date")
    ax_spot.set_ylabel("Spot price")
    ax_vol.grid()
    ax_spot.grid()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "006_30-day_atm_volatility.png", dpi=300)
    plt.close(fig)


def main() -> None:
    data_of_quotes = load_quotes(DATA_DIR)
    res = atm_volatility_series(data_of_quotes)
    res.to_csv(DATA_CSV, index=False)
    plot_atm_vol_quote_days(DATA_CSV)


if __name__ == "__main__":
    main()
