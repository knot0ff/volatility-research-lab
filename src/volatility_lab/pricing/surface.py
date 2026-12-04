"""Implied volatility surface from a clean quote sample."""

import numpy as np
import pandas as pd

from volatility_lab.pricing.black76 import implied_volatilities
from volatility_lab.pricing.parity_forwards import (
    MIN_PAIRS,
    black76_inputs,
    count_pairs,
)

# Slices shorter than this are skipped: their parity fit is too noisy.
MIN_DTE = 7


def implied_volatility_surface(
    quotes: pd.DataFrame, min_dte: float = MIN_DTE
) -> pd.DataFrame:
    """
    Implied volatility of every OTM option, slice by slice.

    `quotes` is the output of `load_quotes` or `build_quote_sample`. For each
    quote date and expiry with at least `min_dte` days and `MIN_PAIRS`
    call-put pairs, F and D are fitted from parity and Black-76 is inverted
    for each OTM option.

    Returns the columns of `black76_inputs` plus `quote_date`, `expire_date`,
    `dte`, `iv`, `k` = ln(K / F) and `w` = iv**2 T.
    """
    parts = []
    for (quote_date, expire_date), quotes_slice in quotes.groupby(
        ["quote_date", "expire_date"]
    ):
        dte = quotes_slice["dte"].iloc[0]
        if dte < min_dte or count_pairs(quotes_slice) < MIN_PAIRS:
            continue
        inputs = black76_inputs(quotes_slice)
        inputs["iv"] = implied_volatilities(inputs)
        inputs["quote_date"] = quote_date
        inputs["expire_date"] = expire_date
        inputs["dte"] = dte
        parts.append(inputs)

    surface = pd.concat(parts, ignore_index=True)
    surface["k"] = np.log(surface["strike"] / surface["forward"])
    surface["w"] = surface["iv"] ** 2 * surface["maturity"]
    return surface
