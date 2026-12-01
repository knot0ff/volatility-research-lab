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