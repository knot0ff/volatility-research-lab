# Research Plan

## 1. Research Topic

Parameter Identifiability, Robust Calibration, and Hedging Risk in Classical and Rough Stochastic Volatility Models.

## 2. Research Motivation

Volatility models differ in their mathematical structure, computational complexity, ability to reproduce observed option prices, and suitability for dynamic risk management.

A model with superior in-sample calibration accuracy does not necessarily provide superior out-of-sample pricing or hedging performance.

## 3. Research Questions

**RQ1.** How does model complexity affect option pricing accuracy across strikes and maturities?

**RQ2.** How stable and identifiable are calibrated model parameters across different market regimes?

**RQ3.** Can identifiability-aware regularization improve calibration stability while retaining pricing accuracy?

**RQ4.** Do improvements in calibration accuracy translate into improvements in out-of-sample pricing and dynamic hedging?

**RQ5.** What is the trade-off between computational cost and empirical model performance?

## 4. Research Hypotheses

**H1.** Model performance depends on option maturity, moneyness, and market regime.

**H2.** Independent historical calibration may produce unstable parameter estimates despite acceptable pricing accuracy.

**H3.** Identifiability-aware regularization may improve parameter stability relative to independent calibration and fixed temporal regularization.

**H4.** More complex volatility models do not necessarily dominate simpler models in out-of-sample pricing and hedging.

**H5.** Rough volatility models may offer advantages in short-maturity implied volatility modeling, subject to empirical validation.

## 5. Model Universe

Black–Scholes and SVI/SSVI are the pricing and implied volatility surface
benchmarks. Heston is the primary stochastic volatility model for the first
calibration study. Bergomi and Rough Bergomi are subsequent extensions.
SABR, CEV, Bates, Rough Heston, and path-dependent models are optional.

## 6. Proposed Research Contribution

Evaluate regularization that depends on the local identifiability of parameter
directions. Compare it with independent calibration, fixed temporal
regularization, and regime-adaptive regularization under a common experimental
protocol.

The first milestone is an independent Heston baseline on a fixed SPX sample.
Recalibrate after controlled quote perturbations within the bid–ask spread and
report changes in fitted parameters and pricing errors. Keep the sample,
pricing objective, and optimizer settings fixed across perturbations.

Assess the originality and limitations of the proposed method through a
targeted literature review.

## 7. Data Requirements

- Historical underlying asset prices.
- Historical option bid and ask quotes.
- Strike prices and expiration dates.
- Option types and exercise conventions.
- Interest rates and dividend information.
- Market volatility indicators.

European-style index options are preferred. American-style options require explicit treatment of exercise-related model limitations.

## 8. Evaluation Metrics

### Pricing

- Implied volatility RMSE and MAE.
- Vega-weighted pricing error.
- Bid-ask spread coverage.

### Calibration

- Parameter stability.
- Parameter sensitivity.
- Identifiability.
- Optimizer convergence.

### Computational Performance

- Pricing runtime.
- Calibration runtime.
- Numerical convergence.
- Accuracy-cost trade-off.

### Out-of-Sample Performance

- Pricing errors on held-out contracts.
- Forward-in-time pricing errors without look-ahead bias.
- Performance across market regimes.

### Hedging

- Hedging P&L.
- Hedging error RMSE.
- Tail losses.
- Transaction cost sensitivity.

## 9. Experimental Integrity

- Use chronological data partitions.
- Avoid look-ahead bias and information leakage.
- Estimate regime classification and calibration hyperparameters using information available at the evaluation date.
- Compare models using consistent market data and evaluation criteria.
- Distinguish risk-neutral pricing dynamics from physical-measure forecasting dynamics.
- Report numerical limitations and unsuccessful experiments.
- Preserve reproducibility through fixed configurations and documented random seeds.

## 10. Expected Deliverables

1. Reproducible financial market data pipeline.
2. Empirical volatility research report.
3. Numerical option pricing library.
4. Comparative volatility model benchmark.
5. Identifiability-aware calibration framework.
6. Out-of-sample pricing and hedging analysis.
7. Final technical research paper.
