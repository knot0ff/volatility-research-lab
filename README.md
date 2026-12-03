# Volatility Research Lab

### Identifiability, Robust Calibration and Hedging Risk in Classical and Rough Stochastic Volatility Models

**Research status:** Work in progress

## Run locally

From the repository root, using Python 3.13 or later:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

The test suite runs without market data. See the [SPX pilot setup](data/README.md)
for the input files and the quote audit command.

## Abstract

Volatility Research Lab is an independent quantitative finance research project investigating the inverse problem of calibrating stochastic volatility models to observed option market prices.

The research focuses on parameter identifiability, numerical stability, calibration uncertainty, and their implications for model risk and dynamic hedging.

The central motivation is that accurate reconstruction of an implied volatility surface does not necessarily imply reliable parameter estimation, predictive performance, or robust hedging.

The project combines mathematical modeling, numerical analysis, statistical inference, optimization, and empirical investigation of historical option market data.

## Research Questions

- To what extent are stochastic volatility model parameters identifiable from observed option prices?
- How does market quote uncertainty propagate into calibrated parameters, option prices, and hedge sensitivities?
- Can sensitivity-aware regularization improve calibration robustness relative to conventional calibration approaches?
- How does model complexity affect numerical stability, generalization, and hedging performance?

## Proposed Research Contribution

The project investigates an identifiability-aware adaptive regularization framework for stochastic volatility calibration.

The proposed approach aims to distinguish well-identified and weakly identified parameter directions and adapt regularization accordingly.

Its effectiveness will be evaluated against independent calibration, fixed temporal regularization, and regime-adaptive calibration.

The originality and limitations of the proposed methodology will be assessed against existing research on inverse problems, stochastic volatility calibration, and model risk.

## Mathematical Framework

The planned research methodology includes:

- Stochastic differential equations and risk-neutral pricing.
- Characteristic functions and Fourier-based option valuation.
- Monte Carlo simulation and numerical convergence analysis.
- Forward variance and rough volatility modeling.
- Nonlinear inverse problems and constrained optimization.
- Sensitivity analysis, singular value decomposition, and parameter identifiability.
- Regularization and uncertainty propagation.
- Statistical evaluation and dynamic hedging.

## Model Universe

| Model | Research role |
|---|---|
| Black–Scholes | Pricing and implied volatility benchmark |
| SVI / SSVI | Implied volatility surface benchmark |
| Heston | Markovian stochastic volatility |
| Bergomi | Forward variance dynamics |
| Rough Bergomi | Non-Markovian rough volatility |

SABR, CEV, Bates, Rough Heston, and path-dependent volatility models are potential extensions, subject to their relevance to the research questions.

## Market Data

The pilot uses historical S&P 500 index (SPX) end-of-day options from OptionsDX,
with 2017 as the target year. See the [data documentation](data/README.md) for
the current input requirements.

The data pipeline will account for quote timestamps, strike prices, expiration conventions, bid-ask spreads, forward prices, discount factors, and static arbitrage restrictions.

The exact pilot file inventory, provider terms, and calibration sample selection
are still to be documented.

## Experimental Methodology

The research framework will evaluate:

- In-sample pricing accuracy.
- Out-of-sample generalization.
- Parameter sensitivity and identifiability.
- Calibration stability under market quote perturbations.
- Numerical accuracy and computational performance.
- Performance across market regimes.
- Hedge sensitivity and dynamic hedging risk, subject to data availability.

Experimental configurations and evaluation criteria will be documented before final model comparisons.

## Repository Structure

- `configs/` — Research and numerical experiment configurations.
- `data/` — Market data documentation and local datasets.
- `experiments/` — Reproducible computational experiments.
- `notebooks/` — Exploratory analysis and research visualizations.
- `research/` — Research methodology, mathematical derivations, and scientific paper.
- `results/` — Empirical results, figures, and statistical tables.
- `src/volatility_lab/` — Core quantitative research library.
- `tests/` — Mathematical and numerical validation.

## Scientific Integrity and Reproducibility

The project distinguishes model assumptions from empirical evidence and risk-neutral pricing from physical-measure forecasting.

Research experiments will use explicit configurations, controlled random number generation, chronological data partitions, numerical validation, and transparent reporting of limitations.

Raw market data are excluded from version control.

## Current Research Status

The repository currently covers the data stage of the project: loading SPX
end-of-day option chains, filtering quotes, and describing bid-ask spreads.
Option pricing and model calibration are not implemented yet.

The [research plan](research/research_plan.md) describes the planned
methodology and model comparisons.

### Stage 01: Market Data Acquisition and Quality Assessment

In progress.

- Done: monthly file loading and a quote audit for 2017 (250 trading dates).
- Done: tested quote filtering with a per-rule report of removed quotes.
- Done: trading calendar audit against FRED S&P 500 closes. One trading day,
  2017-09-27, has no quotes. The vendor spot matches the official close to
  -0.11 +/- 1.23 bp, so it is a snapshot taken at about 16:00.
- Open: AM/PM settlement of third-Friday expirations.

### Stage 02: Empirical Analysis of Market Quote Uncertainty

In progress.

- Done: bid-ask spread analysis by option type, spot log-moneyness, and
  maturity. Of 2,047,210 raw option observations, 1,850,943 remain after
  filtering.
- Under review: the reported call-put asymmetry. The current comparison mixes
  in-the-money and out-of-the-money options, so it should not yet be read as a
  difference between calls and puts.

### Stage 03: Option Pricing and Implied Volatility

In progress.

- Done: forward prices and discount factors from put-call parity, fitted
  across strikes by least squares weighted with bid-ask spreads, for every
  date and expiry of 2017. Beyond 100 days the implied rate is stable at
  about 1.5-2.0%, above the Fed target range. Below 30 days it is too noisy
  to use: 19% of fits give a discount factor above one.
- Open: the source of block-wise parity residuals across strike ranges.
- Planned: Black-76 pricing and implied volatility inversion.
- Implied volatility surface construction and static arbitrage checks.

## Research Paper

A technical research paper will accompany the implementation, documenting the mathematical framework, numerical methods, empirical findings, and limitations.

## Selected References

- Heston (1993). A Closed-Form Solution for Options with Stochastic Volatility with Applications to Bond and Currency Options.
- Gatheral and Jacquier (2014). Arbitrage-Free SVI Volatility Surfaces.
- Bayer, Friz and Gatheral (2016). Pricing Under Rough Volatility.
- Gatheral, Jaisson and Rosenbaum (2018). Volatility Is Rough.
- Guyon and Lekeufack (2023). Volatility Is (Mostly) Path-Dependent.
- Cont and Das (2024). Rough Volatility: Fact or Artefact?
- Abi Jaber and Li (2025). Volatility Models in Practice: Rough, Path-Dependent, or Markovian?

## License

The source code is released under the MIT License.
Third-party market data are subject to their respective licensing terms.
