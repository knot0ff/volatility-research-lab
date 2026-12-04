"""
SPX option data, parity forwards and implied volatilities.

Typical use:

    from volatility_lab import load_quotes, implied_volatility_surface

    quotes = load_quotes("data/raw/spx_options/spx_eod_201706.txt")
    surface = implied_volatility_surface(quotes)
"""

from volatility_lab.data.option_quotes import load_quotes, select_slice
from volatility_lab.hedging.variance_premium import (
    realized_volatility,
    realized_volatility_series,
)
from volatility_lab.pricing.black76 import (
    black76_delta,
    black76_gamma,
    black76_price,
    implied_volatility,
)
from volatility_lab.pricing.parity_forwards import (
    black76_inputs,
    implied_forward_and_discount,
    parity_curve,
)
from volatility_lab.pricing.surface import (
    atm_skew,
    atm_volatility_series,
    implied_volatility_surface,
    skew_exponent,
    smile_summary,
    volatility_at,
)

__all__ = [
    "atm_skew",
    "atm_volatility_series",
    "black76_delta",
    "black76_gamma",
    "black76_inputs",
    "black76_price",
    "implied_forward_and_discount",
    "implied_volatility",
    "implied_volatility_surface",
    "load_quotes",
    "parity_curve",
    "realized_volatility",
    "realized_volatility_series",
    "select_slice",
    "skew_exponent",
    "smile_summary",
    "volatility_at",
]
