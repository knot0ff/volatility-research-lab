# Data

Nothing in `data/raw/` or `data/external/` is committed. Check the OptionsDX
terms before sharing raw files or anything derived from them.

## SPX options (OptionsDX)

Monthly end-of-day files for 2017, extracted into `data/raw/spx_options/`.
The loader reads every `spx_eod*.txt` file in that folder, so keep only the
months you want to use.

Each row holds the call and put quotes of one strike and expiry. Columns
used: `quote_date`, `expire_date`, `dte`, `strike`, `underlying_last`,
`c_bid`, `c_ask`, `p_bid`, `p_ask`, `quote_unixtime`, `expire_unix`.

A quick audit of the raw files (missing, crossed and zero quotes, duplicate
keys, dte range):

```bash
python experiments/001_market_data_audit.py
```

## FRED series

Download as CSV from fred.stlouisfed.org for 2017 and save in
`data/external/`:

| File | Series | Used for |
|---|---|---|
| `sp500_close_fred.csv` | SP500 | trading calendar and spot check |
| `fed_target_L_fred.csv` | DFEDTARL | lower bound of the Fed target range |
| `fed_target_U_fred.csv` | DFEDTARU | upper bound of the Fed target range |

## Open questions

- AM vs PM settlement of third-Friday expiries: `dte` may be off by a few
  hours for AM-settled contracts.
- Whether `dte` counts calendar days to the expiry date or to settlement.
