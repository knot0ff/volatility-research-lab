# Research plan

## Question

A model can fit an implied volatility surface well while its parameters stay
poorly determined: different parameter sets give almost the same prices. If
that happens, daily recalibration produces jumpy parameters and unstable
hedges. The project asks:

1. Which parameters of SVI and Heston are well identified by SPX quotes, and
   which are not?
2. How far do calibrated parameters move when quotes are perturbed within
   their bid-ask spreads?
3. Does regularization that targets the poorly identified directions make
   calibration more stable without losing fit quality?

## Data

SPX end-of-day options for 2017 (OptionsDX). SPX options are European, so no
early-exercise adjustment is needed. Forwards and discount factors come from
put-call parity; only out-of-the-money quotes are used for implied
volatility.

## Steps

1. Data audit and cleaning - done.
2. Parity forwards and discount factors - done.
3. Black-76 implied volatilities - done.
4. Smiles and ATM term structure across 2017.
5. SVI per expiry as a benchmark surface.
6. Heston: characteristic-function pricing, Monte Carlo check, calibration.
7. Identifiability: quote perturbations, Jacobian singular values,
   regularized calibration compared with plain calibration.
8. Optional: rough Bergomi on short maturities.

## How results are judged

- Fit: implied volatility RMSE, share of model prices inside the bid-ask
  spread.
- Stability: day-to-day change of parameters and their spread under quote
  perturbations.
- Out of sample: pricing error on the next day with yesterday's parameters.
