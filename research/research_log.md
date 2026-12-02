# Research Log

## 2026-12-01 — Research Scope and Market Selection

### Research direction

Identifiability, robust calibration, and hedging risk in classical and rough stochastic volatility models.

### Research decisions

- Formulate stochastic volatility calibration as a nonlinear inverse problem.
- Investigate weak parameter identifiability and the propagation of market quote uncertainty.
- Evaluate sensitivity-aware regularization against conventional calibration methods.
- Use Black–Scholes and SVI/SSVI as benchmarks.
- Use Heston as the primary stochastic volatility model, with Bergomi and Rough Bergomi as subsequent extensions.
- Select SPX European-style options as the intended primary market.

### Rationale

European-style options eliminate the early-exercise complication associated with American-style SPY options.

SPX option prices provide cross-sectional information across strikes and maturities, making them suitable for investigating calibration stability and parameter identifiability.

### Preliminary data source

- Provider: OptionsDX
- Instrument: SPX
- Frequency: End of day
- Pilot period: 2017

### Open issues

- Dataset availability, licensing, completeness, and quality.
- Quote timestamps and expiration conventions.
- Forward prices and discount factor estimation.
- Static arbitrage violations.
- Availability of suitable instruments for historical hedging experiments.

### Next milestone

Acquire and audit historical SPX option chains before specifying preprocessing rules or calibration objectives.

## 2026-12-02 — Empirical Analysis of Market Quote Uncertainty

### Objective

Investigate the empirical structure of SPX bid-ask spreads and their dependence on option type, spot log-moneyness, and time to expiration.

### Dataset

Historical SPX end-of-day option chains for 2017, provided by OptionsDX.

| Characteristic | Value |
|---|---:|
| Trading dates | 250 |
| Raw option-chain rows | 1,023,605 |
| Raw option observations | 2,047,210 |
| Filtered observations | 1,850,943 |
| Sample retention | 90.41% |
| Unique strikes | 359 |

### Methodology

- Wide-to-long option chain transformation.
- Filtering based on finite numerical values, positive underlying prices, strikes, maturities, and strictly positive ordered bid-ask quotes.
- Computation of mid-prices, absolute and relative bid-ask spreads, and spot log-moneyness.
- Uniform log-moneyness discretization.
- Approximately geometric maturity discretization.
- Conditional median and quantile estimation.
- Joint moneyness–maturity analysis.

### Empirical Findings

- Median absolute bid-ask spreads are 5.30 index points for calls and 0.49 for puts.
- Median relative spreads are 2.33% for calls and 7.77% for puts.
- Relative spreads generally increase towards out-of-the-money regions.
- The observed maturity dependence is non-monotonic.
- Call and put spread surfaces exhibit asymmetric empirical structures.
- Joint analysis produces 730 non-empty groups and covers 82.19% of the filtered sample.

These findings motivate further investigation of heterogeneous calibration weights and parameter sensitivity to market quote uncertainty.

### Implementation

- Introduced the reusable `option_quotes.py` data processing module.
- Implemented experiment `003_quote_uncertainty.py`.
- Centralized experiment parameters.
- Separated data preparation, empirical analysis, and visualization.
- Generated four scientific figures and four aggregated CSV tables.
- Confirmed preservation of key numerical results after refactoring.

### Limitations

- Single-year preliminary sample.
- End-of-day observations only.
- Potential selection bias caused by positive-bid filtering.
- Spot rather than forward log-moneyness.
- Dependence between observations across contracts and trading dates.
- No established probabilistic interpretation of the bid-ask interval.
- No causal interpretation of the observed call-put asymmetry.

### Next Research Stage

Black–Scholes pricing, numerical implied volatility inversion, and volatility surface construction.