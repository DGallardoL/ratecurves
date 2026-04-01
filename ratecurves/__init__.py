"""
ratecurves — Yield Curve Construction & Fixed Income Analytics
=============================================================

A Python library for building yield curves, pricing bonds,
and computing fixed-income risk metrics using free market data.

Quick Start
-----------
>>> from ratecurves import YieldCurve, Bond
>>> curve = YieldCurve(
...     maturities=[1, 2, 5, 10, 30],
...     zero_rates=[0.048, 0.045, 0.042, 0.041, 0.040],
... )
>>> bond = Bond(coupon_rate=0.05, maturity=10)
>>> bond.price_from_curve(curve)
108.6...

Fetch live Treasury data:
>>> from ratecurves.data import get_latest_curve
>>> curve, rates = get_latest_curve()
"""

__version__ = "0.1.0"

from .curve import YieldCurve, bootstrap_from_par_rates, bootstrap_from_instruments
from .bond import Bond, BondPortfolio
from .models import (
    NelsonSiegel,
    Svensson,
    fit_nelson_siegel,
    fit_svensson,
)
from .risk import (
    macaulay_duration,
    modified_duration,
    effective_duration,
    dv01,
    convexity,
    key_rate_durations,
    price_change_estimate,
)

__all__ = [
    # Core
    "YieldCurve",
    "bootstrap_from_par_rates",
    "bootstrap_from_instruments",
    # Bonds
    "Bond",
    "BondPortfolio",
    # Models
    "NelsonSiegel",
    "Svensson",
    "fit_nelson_siegel",
    "fit_svensson",
    # Risk
    "macaulay_duration",
    "modified_duration",
    "effective_duration",
    "dv01",
    "convexity",
    "key_rate_durations",
    "price_change_estimate",
]
