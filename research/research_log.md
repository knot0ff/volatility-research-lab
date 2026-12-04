# Research log

## 2026-12-01 - Scope

Settled on parameter identifiability and calibration stability of stochastic
volatility models as the topic. Heston is the main model, SVI the benchmark
surface, rough Bergomi an optional extension.

Chose SPX over SPY: SPX options are European, so there is no early exercise
to model. Data: OptionsDX end-of-day chains, 2017 as the pilot year.

## 2026-12-02 - Bid-ask spreads

Experiment 003. Out of 2,047,210 option quotes, 1,850,943 pass the filters.
Median spread is 5.30 points (2.3% of mid) for calls and 0.49 points (7.8%)
for puts. Relative spreads grow away from the money.

The call-put difference should not be read as a difference between calls and
puts: the comparison mixes ITM and OTM options, and moneyness here is
measured against spot, not the forward. Revisit once forwards are available.

## 2026-12-03 - Calendar and spot check

Experiment 004. Compared quote dates with FRED S&P 500 closes. One trading
day, 2017-09-27, has no quotes. The vendor's `underlying_last` differs from
the official close by -0.11 +/- 1.23 bp, so the quotes are a near-close
snapshot and the spot can be taken as the 16:00 close.

## 2026-12-04 - Forwards and discount factors

Experiment 005. Fitted C - P = D (F - K) across strikes for every date and
expiry, weighting strikes by their bid-ask spreads.

- Beyond 30 days the implied rate is about 1.5-1.6%, above the Fed target
  range. Option-implied rates are known to sit above T-bill rates, so this
  is not a bug.
- Below 30 days the rate is useless: an error of 0.001 in D becomes over 1 pp
  in the rate. 19% of 7-30 day slices give D > 1. F is still fine there.

Looked at the residuals of one fit (2017-06-01, 30-day expiry) in a notebook.
They stay within the bid-ask spread; ITM quotes are the noisy ones. Decision:
use only OTM options from here on.

## 2026-12-04 - Black-76 and implied volatility

Wrote Black-76 pricing and implied volatility inversion (Brent's method on
[1e-6, 5]). All 814,224 OTM quotes of 2017 (dte >= 7) are within the
no-arbitrage bounds. First smile, 2017-06-01, 30 days: ATM volatility 7.5%,
ranging from 6% to 44% on the far OTM puts.

A side observation from the tests: for a deep ITM option at low volatility
the time value falls below floating-point precision and the implied
volatility cannot be recovered. Another reason to stay with OTM quotes.

Next: smiles and ATM term structure across the year, then SVI.
