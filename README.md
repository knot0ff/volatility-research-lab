# Volatility Research Lab

How well can the parameters of a stochastic volatility model be pinned down
from option prices? This project calibrates standard models (SVI, Heston,
later rough Bergomi) to SPX options and looks at which parameters the market
quotes actually determine, how quote noise moves them, and whether
regularization makes calibration more stable.

Work in progress. The data stage, implied volatilities and a first look at
the smiles are done; model calibration is next.

## Data

End-of-day SPX option chains for 2017 from OptionsDX, plus three FRED series:
S&P 500 closes (SP500) and the Fed funds target range (DFEDTARL, DFEDTARU).
Raw data are not in the repository; see [data/README.md](data/README.md).

## Results so far

**Data quality.** The files cover 250 of 251 trading days (2017-09-27 is
missing). The vendor's spot matches the official close to -0.11 +/- 1.23 bp,
so quotes are a snapshot taken around the 16:00 close. Of 2,047,210 option
quotes, 1,850,943 survive basic filters (positive bid, ask above bid, dte > 0).

**Forwards and discount factors.** For each date and expiry, F and D are
fitted from put-call parity across strikes by least squares weighted with
bid-ask spreads (8,654 slices). The implied rate is around 1.5-1.6% beyond
30 days, above the Fed target range, which agrees with the known premium of
option-implied rates over T-bills. Below 30 days the fit is too noisy to use
for rates: 19% of such slices give D > 1.

![Short parity-implied rate against the Fed target range](results/figures/004_short_rate.png)

**Which quotes to use.** Parity residuals stay within the bid-ask spread, but
in-the-money quotes have wide spreads and almost no time value. Only
out-of-the-money options are used for implied volatility: puts below F and
calls above F.

**Implied volatility.** Black-76 prices are inverted with Brent's method. All
814,224 OTM quotes of 2017 lie within the no-arbitrage price bounds, so every
one has an implied volatility.

**Smiles.** On 2017-06-01 every maturity shows the usual index skew: far
out-of-the-money puts trade at 20-37% volatility, the ATM at 6.6% for 8 days
rising to 16.8% for 2.5 years. Total variance increases with maturity at every
k, so there is no calendar arbitrage on that date.

![Smiles and total variance on 2017-06-01](results/figures/005_smiles.png)

**ATM skew.** The skew falls with maturity roughly as a power of it:
|skew| ~ T^(-alpha) with alpha between 0.36 and 0.51 beyond 30 days on four
dates of 2017. Below about a month the skew flattens out, and on 2017-03-01 it
even rises with maturity up to two months, so a single power law does not fit
the whole range.

![Decay of the ATM skew on four dates of 2017](results/figures/005_skew_decay.png)

## Next steps

1. SVI fit per expiry.
2. Heston: pricing via the characteristic function, a Monte Carlo check, and
   calibration.
3. Identifiability: recalibrate after perturbing quotes within the bid-ask
   spread, look at the singular values of the Jacobian, and test
   regularization.

## Layout

- `src/volatility_lab/data/` - loading and cleaning option chains.
- `src/volatility_lab/pricing/` - parity forwards, Black-76, implied volatility,
  smile measures.
- `experiments/` - scripts that produce the tables and figures in `results/`.
- `research/` - research plan and log.
- `notebooks/` - exploratory work.
- `tests/` - unit tests; they run without market data.

## Running

Python 3.13 or later:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

From raw files to implied volatilities in two calls:

```python
from volatility_lab import (
    implied_volatility_surface,
    load_quotes,
    parity_curve,
    smile_summary,
)

quotes = load_quotes("data/raw/spx_options/spx_eod_201706.txt")  # or the folder
curve = parity_curve(quotes)                # F, D and rate for every slice
surface = implied_volatility_surface(quotes)  # iv, k = ln(K/F), w = iv^2 T
summary = smile_summary(surface)              # ATM vol and skew per expiry
```

Experiments are run from the repository root and write to `results/`:

| Script | What it does |
|---|---|
| `001_market_data_audit.py` | counts missing, crossed and zero quotes in the raw files |
| `002_quote_uncertainty.py` | bid-ask spreads by option type, moneyness and maturity |
| `003_data_revision.py` | trading calendar and vendor spot against FRED |
| `004_forward_discount_analysis.py` | parity forwards, discount factors and implied rates |
| `005_volatility_smiles.py` | smiles, term structure and ATM skew decay |

## References

- Black (1976). The Pricing of Commodity Contracts.
- Heston (1993). A Closed-Form Solution for Options with Stochastic Volatility.
- Gatheral and Jacquier (2014). Arbitrage-Free SVI Volatility Surfaces.
- Bayer, Friz and Gatheral (2016). Pricing Under Rough Volatility.
- Gatheral, Jaisson and Rosenbaum (2018). Volatility Is Rough.
- van Binsbergen, Diamond and Grotteria (2022). Risk-Free Interest Rates.

## License

Code under the MIT License. Market data are subject to the providers' terms.
