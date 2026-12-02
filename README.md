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

The initial research infrastructure includes financial return
and annualized volatility utilities, a seeded Monte Carlo
experiment for estimator bias and variance, and an SPX
option chain data pipeline.

The [research plan](research/research_plan.md) describes
the planned methodology and model comparisons.

### Stage 01 — Market Data Acquisition and Quality Assessment

Completed using historical SPX end-of-day option chains for 2017.

### Stage 02 — Empirical Analysis of Market Quote Uncertainty

Completed.

- Option chain transformation and quote filtering.
- Absolute and relative bid-ask spread analysis.
- Conditional spread analysis across spot log-moneyness and maturity.
- Joint moneyness–maturity spread analysis.
- Reproducible numerical results and scientific visualizations.

The empirical study covers 2,047,210 raw option observations across 250 trading dates, with 1,850,943 observations retained after filtering.

The results reveal substantial heterogeneity in quoted spreads across the option surface, motivating further investigation of calibration weighting schemes and parameter sensitivity to market quote uncertainty.

### Stage 03 — Option Pricing and Implied Volatility

Next research stage.

- Black–Scholes pricing framework.
- Numerical implied volatility inversion.
- Implied volatility surface construction.
- Static arbitrage assessment.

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
