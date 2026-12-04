# Research log

## 2026-12-01 - Scope

Settled on parameter identifiability and calibration stability of stochastic
volatility models as the topic. Heston is the main model, SVI the benchmark
surface, rough Bergomi an optional extension.

Chose SPX over SPY: SPX options are European, so there is no early exercise
to model. Data: OptionsDX end-of-day chains, 2017 as the pilot year.

## 2026-12-02 - Bid-ask spreads

Experiment 002. Out of 2,047,210 option quotes, 1,850,943 pass the filters.
Median spread is 5.30 points (2.3% of mid) for calls and 0.49 points (7.8%)
for puts. Relative spreads grow away from the money.

The call-put difference should not be read as a difference between calls and
puts: the comparison mixes ITM and OTM options, and moneyness here is
measured against spot, not the forward. Revisit once forwards are available.

## 2026-12-03 - Calendar and spot check

Experiment 003. Compared quote dates with FRED S&P 500 closes. One trading
day, 2017-09-27, has no quotes. The vendor's `underlying_last` differs from
the official close by -0.11 +/- 1.23 bp, so the quotes are a near-close
snapshot and the spot can be taken as the 16:00 close.

## 2026-12-04 - Forwards and discount factors

Experiment 004. Fitted C - P = D (F - K) across strikes for every date and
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


## 2026-12-04 - Smiles and the ATM skew

Experiment 005, four dates (first trading day of March, June, September and
December).

- 2017-06-01: skew at every maturity; the bottom of the smile sits slightly
  to the right of the money (k around +0.01 to +0.1). ATM volatility rises
  from 6.6% at 8 days to 16.8% at 932 days: a very calm market expected to
  revert upwards. Total variance curves do not cross.
- At fixed k = -0.1 the volatility falls with maturity, at k = 0 it rises,
  and the curves meet at long maturities: the smile flattens.
- ATM skew, measured as the slope of iv on k within |k| < 0.5 sigma sqrt(T).
  A fixed window |k| < 0.02 was wrong: at short maturities it covers two
  standard deviations, takes in the curved bottom of the smile and produced
  a false plateau of the skew.
- Power law |skew| ~ T^(-alpha) beyond 30 days: alpha = 0.36, 0.50, 0.51,
  0.41 on the four dates. Over all maturities the fit is poor: in log-log the
  points bend, the skew flattens below a month, and on 2017-03-01 it grows
  with maturity up to about 70 days.

Not settled: whether the short-end flattening is real or noise from the
weekly expiries. Rough volatility predicts alpha near 0.4 down to the
shortest maturities; Heston predicts a flat skew at short maturities and a
faster decay at long ones. Need more dates before reading much into it.

Next: SVI per expiry, then Heston.

## 2026-12-05 - Variance risk premium

Experiment 006. Each trading day of 2017: the expiry closest to 30 days, its
ATM volatility (k = 0, interpolated between the two nearest OTM strikes), and
the realized volatility of the FRED closes from that day to expiry.

- 250 days; the chosen expiry is 28-32 days away. Implied ATM volatility from
  6.3% to 13.4%, peaking on 2017-04-13. VIX sits higher, around 11, because
  it prices the whole smile, not the ATM point.
- 231 options expire before the end of the FRED data. Implied 8.4% on average,
  realized 6.7%; implied above realized on 83% of the days.
- Implied volatility uses calendar time (dte / 365), realized uses 252
  trading days. Over a month the two clocks differ by about 2-3% of the
  volatility, small next to the 1.75 pp gap.

Then the hedge: sell the ATM call at the implied volatility, hold D N(d1)
forwards each day (forward from spot with the sale-date carry), cash at the
parity rate, pay the payoff at expiry. Ported from the hedging-error course
project with N. Novikov, Black-Scholes replaced by Black-76.

- On simulated paths with realized = implied volatility the mean P&L is zero
  within its standard error; selling below the realized volatility loses.
- 2017: mean P&L 2.9 points per call (13% of the premium), positive on 75% of
  sales. Correlation with the gamma part 0.96, with implied minus realized
  variance 0.86.
- 57 losing sales, all but 7 sold between April and August; the worst are
  July sales whose window took in the August selloff. Calls sold on
  2017-05-17 and 2017-08-10 themselves made 6.9 and 11.3 points: they were
  priced at the post-shock volatility.

Open: monthly expiries are AM-settled on the opening print, the hedge uses
the close of the expiry day. One calm year says little about the tail risk of
selling volatility.
