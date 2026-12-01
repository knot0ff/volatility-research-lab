# Volatility Research Lab

### From Classical to Rough Volatility: Comparative Modeling, Regime-Adaptive Calibration and Dynamic Hedging

**Status:** Active research and development

## Overview

Volatility Research Lab is an independent quantitative finance research project focused on mathematical modeling, numerical implementation, calibration, and empirical evaluation of volatility models using historical financial market data.

The project investigates the trade-off between mathematical complexity, numerical efficiency, calibration stability, predictive performance, and dynamic hedging effectiveness across classical, stochastic, and rough volatility models.

## Research Objectives

- Develop a reproducible financial market data processing pipeline.
- Investigate empirical properties of asset returns and volatility.
- Construct and analyze implied volatility surfaces.
- Implement classical, local, stochastic, and rough volatility models.
- Develop and benchmark numerical option pricing algorithms.
- Investigate parameter identifiability and calibration stability.
- Design a regime-adaptive calibration framework.
- Evaluate out-of-sample pricing and dynamic hedging performance.
- Document mathematical derivations, numerical experiments, and empirical findings.

## Model Universe

| Model | Classification | Research Focus |
|---|---|---|
| Black–Scholes | Constant volatility | Benchmark pricing and implied volatility |
| CEV | Local volatility | State-dependent volatility |
| SABR | Stochastic volatility | Smile dynamics and asymptotic pricing |
| Heston | Stochastic volatility | Mean-reverting variance and Fourier pricing |
| Bergomi | Forward variance | Forward variance dynamics |
| Rough Bergomi | Rough volatility | Non-Markovian volatility dynamics |

Potential extensions include Bates and Rough Heston models.

## Central Research Question

Does increasing the mathematical and computational complexity of volatility models lead to meaningful improvements in calibration stability, out-of-sample pricing accuracy, and dynamic hedging performance across different market regimes?

The proposed research direction investigates regime-adaptive regularization as a method for balancing market fit, parameter stability, and responsiveness to changing market conditions.

## Research Methodology

The planned evaluation framework includes:

- Historical option market calibration.
- Bid-ask-aware pricing error analysis.
- Parameter sensitivity and identifiability analysis.
- Numerical convergence and computational benchmarks.
- Chronological train-validation-test separation.
- Out-of-sample model evaluation.
- Market regime analysis.
- Dynamic hedging experiments.
- Statistical robustness and sensitivity analysis.

## Repository Structure

- `configs/` — Research and experiment configurations.
- `data/` — Data documentation and local market datasets.
- `experiments/` — Reproducible numerical experiments.
- `notebooks/` — Exploratory analysis and research visualizations.
- `research/` — Mathematical derivations, methodology, and research logs.
- `results/` — Research figures and statistical tables.
- `src/volatility_lab/` — Core quantitative research library.
- `tests/` — Numerical and mathematical validation tests.

## Technology Stack

Python, NumPy, Sci