# SPX options pilot

The research configuration names OptionsDX as the source, SPX end-of-day options
as the instrument, and 2017 as the pilot year. Record the exact provider dataset
and file inventory with each empirical result. Consult the provider's access and
redistribution terms before sharing raw files or derived summaries. The
repository's MIT license covers the project code.

## Files and audit

Place the extracted monthly files in `data/raw/spx_options/`. The current loader
expects comma-separated text files matching `spx_eod*.txt`. The loader reads
every matching file in that directory, so include only the months intended for
the run. Raw data are excluded from Git.

The loader normalizes header case, surrounding whitespace, and square brackets.
The audit uses the following normalized fields:

| Purpose | Fields |
|---|---|
| Date coverage | `quote_date`, `expire_date` |
| Duplicate-key check | `quote_unixtime`, `expire_unix`, `strike` |
| Call and put quotes | `c_bid`, `c_ask`, `p_bid`, `p_ask` |
| Vendor-reported time to expiry | `dte` |

After installing the project as described in the [main README](../README.md),
run from the repository root:

```bash
python experiments/002_market_data_audit.py
```

The audit prints counts to the terminal. The quote categories overlap: a
positive locked quote counts both as locked and as positive ordered. The
duplicate-key count reports rows beyond the first occurrence of each
timestamp–expiry–strike key. The current loader concatenates monthly tables
without validating the full schema of each file, so an absent column in one
file may appear as missing values after concatenation.

## Before calibration

Confirm the vendor's definition of DTE, timestamp conventions, and settlement
times before assigning model maturities, especially for rows with `DTE=0`.
Document the input inventory, date coverage, and any quote exclusions with the
pilot results.
