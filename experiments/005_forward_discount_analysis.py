"""Forward prices, discount factors, and implied rates from put-call parity.

For every quote date and expiry, fits put-call parity C - P = D (F - K) across
strikes, and reports the implied forward F, discount factor D, and continuously
compounded rate r = -ln(D) / T.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from volatility_lab.data.market_data import load_option_dataset
from volatility_lab.data.option_quotes import build_quote_sample
from volatility_lab.pricing.parity_forwards import implied_forward_and_discount

OPTIONS_DIR = Path("data/raw/spx_options")
TABLES_DIR = Path("results/tables")
FIGURES_DIR = Path("results/figures")

DAYS_PER_YEAR = 365
# Fewest call-put pairs needed to fit a line through the parity residuals.
MIN_PAIRS = 3
# Shortest maturity, in days, shown in the rate figures.
MIN_DTE_FOR_RATES = 7

# Slice shown in the parity fit example.
EXAMPLE_DATE = pd.Timestamp("2017-06-01")
EXAMPLE_DTE = 30
# Dates shown in the rate term structure figure.
TERM_STRUCTURE_DATES = ["2017-03-01", "2017-06-01", "2017-09-01", "2017-12-01"]
# Target dte for the short-rate time series.
SHORT_RATE_DTE = 30

# Federal funds target range in 2017 (lower, upper, in percent), effective from
# the day after each FOMC decision.
FED_TARGET_RANGE = pd.DataFrame(
    {
        "start": pd.to_datetime(
            ["2017-01-01", "2017-03-16", "2017-06-15", "2017-12-14"]
        ),
        "lower": [0.50, 0.75, 1.00, 1.25],
        "upper": [0.75, 1.00, 1.25, 1.50],
    }
)

# Maturity buckets, in days, for the plausibility checks.
MATURITY_BUCKETS = [MIN_DTE_FOR_RATES, 30, 100, np.inf]
MATURITY_LABELS = ["7-30 days", "30-100 days", "100+ days"]

# Economic bounds every parity fit should meet in 2017. Each check maps the
# parity table to a boolean Series: True means the slice passes. NaN fails.
PLAUSIBILITY_CHECKS = {
    "at least 10 call-put pairs": lambda c: c["n_pairs"] >= 10,
    "0 < D <= 1": lambda c: (c["discount"] > 0) & (c["discount"] <= 1),
    "0% <= r <= 5%": lambda c: c["rate"].between(0.0, 0.05),
    "|r - Fed mid| <= 1 pp": lambda c: (c["rate"] - c["fed_mid"]).abs() <= 0.01,
    "|F / S - 1| <= 2%": lambda c: c["forward_premium_bps"].abs() <= 200,
}

# Analysis


def count_pairs(quotes: pd.DataFrame) -> int:
    """Number of strikes that have both a call and a put quote."""
    types_per_strike = quotes.groupby("strike")["option_type"].nunique()
    return int((types_per_strike == 2).sum())


def estimate_parity_curve(quotes: pd.DataFrame) -> pd.DataFrame:
    """
    Fit put-call parity for every quote date and expiry.

    Parameters
    ----------
    quotes : pd.DataFrame
        Long-format quotes, as returned by `build_quote_sample`.

    Returns
    -------
    pd.DataFrame
        One row per quote date and expiry with columns `quote_date`,
        `expire_date`, `dte`, `spot`, `n_pairs`, `forward`, `discount`,
        `rate` (continuously compounded, as a fraction per year), and
        `forward_premium_bps` (forward over spot, minus one, in basis points).
        `forward`, `discount`, and the columns derived from them are NaN when
        fewer than `MIN_PAIRS` strikes have both a call and a put.
    """
    rows = []
    for (quote_date, expire_date), group in quotes.groupby(
        ["quote_date", "expire_date"]
    ):
        n_pairs = count_pairs(group)
        forward, discount = np.nan, np.nan
        if n_pairs >= MIN_PAIRS:
            forward, discount = implied_forward_and_discount(group)
        rows.append(
            {
                "quote_date": quote_date,
                "expire_date": expire_date,
                "dte": group["dte"].iloc[0],
                "spot": group["underlying_last"].iloc[0],
                "n_pairs": n_pairs,
                "forward": forward,
                "discount": discount,
            }
        )
    curve = pd.DataFrame(rows)
    years = curve["dte"] / DAYS_PER_YEAR
    curve["rate"] = -np.log(curve["discount"]) / years
    curve["forward_premium_bps"] = (curve["forward"] / curve["spot"] - 1) * 10**4
    return curve


def select_slice(quotes: pd.DataFrame, date: pd.Timestamp, dte: float) -> pd.DataFrame:
    """Quotes of one date for the expiry whose dte is closest to `dte`."""
    day = quotes[quotes["quote_date"] == date]
    expiries = day.groupby("expire_date")["dte"].first()
    expiry = (expiries - dte).abs().idxmin()
    return day[day["expire_date"] == expiry]


def short_rate_series(curve: pd.DataFrame, dte: float) -> pd.DataFrame:
    """For each quote date, the parity fit whose dte is closest to `dte`."""
    valid = curve.dropna(subset=["rate"])
    valid = valid[valid["dte"] >= MIN_DTE_FOR_RATES]
    closest = (valid["dte"] - dte).abs().groupby(valid["quote_date"]).idxmin()
    return valid.loc[closest].set_index("quote_date")


def fed_target_midpoint(dates: pd.Series) -> pd.Series:
    """Midpoint of the Fed funds target range on each date, as a fraction."""
    midpoint = (FED_TARGET_RANGE["lower"] + FED_TARGET_RANGE["upper"]) / 200
    steps = pd.Series(midpoint.to_numpy(), index=FED_TARGET_RANGE["start"])
    positions = steps.index.searchsorted(dates, side="right") - 1
    return pd.Series(steps.to_numpy()[positions], index=dates.index)


def plausibility_table(curve: pd.DataFrame) -> pd.DataFrame:
    """
    Check the parity fits against economic bounds, by maturity bucket.

    Parameters
    ----------
    curve : pd.DataFrame
        Output of `estimate_parity_curve`.

    Returns
    -------
    pd.DataFrame
        One row per check and maturity bucket, for slices with dte of at least
        `MIN_DTE_FOR_RATES`, with columns `check`, `maturity`, `slices`,
        `failed`, and `share_failed`. A slice without a fit fails every check.
    """
    usable = curve[curve["dte"] >= MIN_DTE_FOR_RATES].copy()
    usable["fed_mid"] = fed_target_midpoint(usable["quote_date"])
    usable["maturity"] = pd.cut(
        usable["dte"], bins=MATURITY_BUCKETS, labels=MATURITY_LABELS, right=False
    )
    rows = []
    for name, check in PLAUSIBILITY_CHECKS.items():
        passed = check(usable)
        for maturity, group in passed.groupby(usable["maturity"], observed=True):
            rows.append(
                {
                    "check": name,
                    "maturity": maturity,
                    "slices": len(group),
                    "failed": int((~group).sum()),
                }
            )
    table = pd.DataFrame(rows)
    table["share_failed"] = table["failed"] / table["slices"]
    return table


# Visualization


def plot_parity_fit(example: pd.DataFrame) -> None:
    """Plot C - P against the strike for one slice, with the fitted line."""
    forward, discount = implied_forward_and_discount(example)
    wide = example.pivot(
        index="strike", columns="option_type", values="mid_price"
    ).dropna()
    strikes = wide.index.to_numpy()
    call_minus_put = (wide["call"] - wide["put"]).to_numpy()
    fitted = discount * (forward - strikes)
    spot = example["underlying_last"].iloc[0]

    fig, axes = plt.subplots(
        2, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
    )
    axes[0].scatter(
        strikes, call_minus_put, s=10, color="tab:blue", label="C - P (mid)"
    )
    axes[0].plot(strikes, fitted, color="black", lw=1, label="Fitted D (F - K)")
    axes[0].axvline(spot, color="tab:grey", ls=":", label="Spot")
    axes[0].axvline(forward, color="tab:red", ls="--", lw=1, label="Implied forward")
    axes[0].set_ylabel("C - P (index points)")
    axes[0].legend()
    axes[0].grid(alpha=0.2)

    axes[1].scatter(strikes, call_minus_put - fitted, s=10, color="tab:blue")
    axes[1].axhline(0, color="black", lw=0.8)
    axes[1].axvline(spot, color="tab:grey", ls=":")
    axes[1].set_xlabel("Strike")
    axes[1].set_ylabel("Residual (index points)")
    axes[1].grid(alpha=0.2)

    date = example["quote_date"].iloc[0].date()
    expiry = example["expire_date"].iloc[0].date()
    fig.suptitle(
        f"Put-Call Parity Fit, {date}, expiry {expiry}: "
        f"F = {forward:.2f}, D = {discount:.5f}"
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "005_parity_fit_example.png", dpi=300)
    plt.close(fig)


def plot_rate_term_structure(curve: pd.DataFrame) -> None:
    """Plot the implied rate against maturity on a few quote dates."""
    fig, ax = plt.subplots(figsize=(12, 6))
    for date in pd.to_datetime(TERM_STRUCTURE_DATES):
        day = curve[(curve["quote_date"] == date) & (curve["dte"] >= MIN_DTE_FOR_RATES)]
        day = day.dropna(subset=["rate"])
        ax.plot(day["dte"], day["rate"] * 100, marker=".", label=str(date.date()))
    ax.set_xscale("log")
    ax.set_xlabel("Days to expiry (log scale)")
    ax.set_ylabel("Implied rate, -ln(D)/T (%)")
    ax.set_title("Parity-Implied Rate Term Structure (2017)")
    ax.legend(title="Quote date")
    ax.grid(alpha=0.2, which="both")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "005_rate_term_structure.png", dpi=300)
    plt.close(fig)


def plot_short_rate(short_rate: pd.DataFrame) -> None:
    """Plot the short implied rate over 2017 against the Fed target range."""
    fig, ax = plt.subplots(figsize=(12, 6))
    ends = list(FED_TARGET_RANGE["start"].iloc[1:]) + [pd.Timestamp("2018-01-01")]
    for (_, row), end in zip(FED_TARGET_RANGE.iterrows(), ends):
        ax.fill_between(
            [row["start"], end],
            row["lower"],
            row["upper"],
            color="tab:orange",
            alpha=0.2,
            label="Fed funds target range" if row["start"].month == 1 else None,
        )
    ax.plot(
        short_rate.index,
        short_rate["rate"] * 100,
        color="tab:blue",
        lw=1,
        marker=".",
        ms=3,
        label=f"Parity-implied rate, expiry closest to {SHORT_RATE_DTE} days",
    )
    ax.set_xlabel("Quote date")
    ax.set_ylabel("Rate (%)")
    ax.set_title("Short Parity-Implied Rate Against the Fed Target Range (2017)")
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "005_short_rate.png", dpi=300)
    plt.close(fig)


# Experiment execution


def main() -> None:
    """Fit put-call parity for every date and expiry, and save tables and figures."""
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    chains = load_option_dataset(OPTIONS_DIR)
    quotes, _ = build_quote_sample(chains)

    curve = estimate_parity_curve(quotes)
    curve.to_csv(TABLES_DIR / "005_parity_forwards.csv", index=False)
    short_rate = short_rate_series(curve, SHORT_RATE_DTE)

    plot_parity_fit(select_slice(quotes, EXAMPLE_DATE, EXAMPLE_DTE))
    plot_rate_term_structure(curve)
    plot_short_rate(short_rate)

    checks = plausibility_table(curve)
    checks.to_csv(TABLES_DIR / "005_plausibility_checks.csv", index=False)

    fitted = curve.dropna(subset=["discount"])
    usable = fitted[fitted["dte"] >= MIN_DTE_FOR_RATES]
    print(f"Date-expiry slices: {len(curve):,}")
    print(
        f"Slices with fewer than {MIN_PAIRS} call-put pairs: {len(curve) - len(fitted)}"
    )
    print(f"Slices with dte >= {MIN_DTE_FOR_RATES}: {len(usable):,}")
    print("\nImplied rate (%), dte >= 7:")
    print((usable["rate"] * 100).describe().round(3).to_string())
    print("\nShare of slices failing each check, by maturity:")
    shares = checks.pivot(index="check", columns="maturity", values="share_failed")
    print(
        shares.loc[list(PLAUSIBILITY_CHECKS), MATURITY_LABELS].to_string(
            float_format="{:.1%}".format
        )
    )
    print("\nShort rate (%) by month, median:")
    monthly = short_rate["rate"].groupby(short_rate.index.month).median() * 100
    print(monthly.round(3).to_string())


if __name__ == "__main__":
    main()
