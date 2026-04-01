"""
Fixed-income risk metrics.

Implements:
- Macaulay Duration
- Modified Duration
- Effective Duration (numerical)
- Dollar Duration (DV01)
- Convexity
- Key Rate Durations
"""

import numpy as np
from typing import Union, List, Optional, Dict

from .bond import Bond
from .curve import YieldCurve


def macaulay_duration(bond: Bond, ytm: float) -> float:
    """
    Macaulay duration — weighted average time to receive cash flows.

    D_mac = (1/P) * Σ [t_i * CF_i / (1 + y/m)^(t_i * m)]

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm : float
        Yield-to-maturity (annual, compounded at bond frequency).

    Returns
    -------
    float
        Macaulay duration in years.

    Examples
    --------
    >>> from ratecurves import Bond
    >>> from ratecurves.risk import macaulay_duration
    >>> bond = Bond(coupon_rate=0.05, maturity=10)
    >>> macaulay_duration(bond, 0.05)
    7.98...
    """
    times = bond.cash_flow_times
    cfs = bond.cash_flows
    y_per = ytm / bond.freq
    periods = times * bond.freq
    pv_cfs = cfs / (1 + y_per) ** periods
    price = np.sum(pv_cfs)
    return float(np.sum(times * pv_cfs) / price)


def modified_duration(bond: Bond, ytm: float) -> float:
    """
    Modified duration = Macaulay Duration / (1 + y/m).

    Approximates the percentage price change for a 1% change in yield:
    dP/P ≈ -D_mod * dy

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm : float
        Yield-to-maturity.

    Returns
    -------
    float
        Modified duration in years.
    """
    d_mac = macaulay_duration(bond, ytm)
    return d_mac / (1 + ytm / bond.freq)


def effective_duration(
    bond: Bond, curve: YieldCurve, shift_bp: float = 1.0
) -> float:
    """
    Effective (option-adjusted) duration via finite differences.

    D_eff = (P_down - P_up) / (2 * P_0 * Δy)

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    curve : YieldCurve
        Base yield curve.
    shift_bp : float
        Parallel shift in basis points.

    Returns
    -------
    float
        Effective duration in years.
    """
    dy = shift_bp / 10000.0
    p0 = bond.price_from_curve(curve)
    p_up = bond.price_from_curve(curve.shift(shift_bp))
    p_down = bond.price_from_curve(curve.shift(-shift_bp))
    return (p_down - p_up) / (2 * p0 * dy)


def dv01(bond: Bond, ytm: float) -> float:
    """
    Dollar value of a basis point (DV01 / PVBP).

    DV01 = |dP| for a 1bp change in yield.

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm : float
        Yield-to-maturity.

    Returns
    -------
    float
        DV01 per 100 face value.
    """
    p_up = bond.price_from_ytm(ytm + 0.0001)
    p_down = bond.price_from_ytm(ytm - 0.0001)
    return abs(p_down - p_up) / 2.0


def convexity(bond: Bond, ytm: float) -> float:
    """
    Bond convexity.

    C = (1/P) * Σ [t_i * (t_i + 1/m) * CF_i / (1 + y/m)^(t_i*m + 2)]

    The second-order correction to the price-yield relationship:
    dP/P ≈ -D_mod * dy + 0.5 * C * dy²

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm : float
        Yield-to-maturity.

    Returns
    -------
    float
        Convexity (years²).
    """
    times = bond.cash_flow_times
    cfs = bond.cash_flows
    y_per = ytm / bond.freq
    periods = times * bond.freq
    price = bond.price_from_ytm(ytm)

    # Numerical convexity using second derivative
    dp = 0.0001
    p_up = bond.price_from_ytm(ytm + dp)
    p_down = bond.price_from_ytm(ytm - dp)
    return (p_up + p_down - 2 * price) / (price * dp**2)


def key_rate_durations(
    bond: Bond,
    curve: YieldCurve,
    key_maturities: Optional[List[float]] = None,
    shift_bp: float = 1.0,
    width: float = 1.0,
) -> Dict[float, float]:
    """
    Key rate durations — sensitivity to localized yield curve shifts.

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    curve : YieldCurve
        Base yield curve.
    key_maturities : list of float, optional
        Maturities for key rate analysis.
        Default: [0.5, 1, 2, 3, 5, 7, 10, 20, 30].
    shift_bp : float
        Shift magnitude in basis points.
    width : float
        Half-width of the triangular bump (years).

    Returns
    -------
    dict
        {maturity: key_rate_duration} for each key maturity.

    Examples
    --------
    >>> from ratecurves import Bond, YieldCurve
    >>> from ratecurves.risk import key_rate_durations
    >>> curve = YieldCurve([1, 5, 10, 30], [0.04, 0.042, 0.041, 0.040])
    >>> bond = Bond(coupon_rate=0.05, maturity=10)
    >>> krd = key_rate_durations(bond, curve)
    """
    if key_maturities is None:
        key_maturities = [0.5, 1, 2, 3, 5, 7, 10, 20, 30]

    # Filter to maturities within the curve range
    max_t = curve.maturities[-1]
    key_maturities = [m for m in key_maturities if m <= max_t + 0.01]

    dy = shift_bp / 10000.0
    p0 = bond.price_from_curve(curve)
    krd = {}

    for km in key_maturities:
        curve_up = curve.key_rate_shift(km, shift_bp, width)
        curve_down = curve.key_rate_shift(km, -shift_bp, width)
        p_up = bond.price_from_curve(curve_up)
        p_down = bond.price_from_curve(curve_down)
        krd[km] = (p_down - p_up) / (2 * p0 * dy)

    return krd


def price_change_estimate(
    bond: Bond, ytm: float, dy_bp: float
) -> Dict[str, float]:
    """
    Estimate price change using duration and convexity.

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm : float
        Current yield-to-maturity.
    dy_bp : float
        Yield change in basis points.

    Returns
    -------
    dict
        Dictionary with:
        - 'duration_effect': Price change from duration
        - 'convexity_effect': Price change from convexity
        - 'total_estimate': Sum of both effects
        - 'actual_change': Exact price change
    """
    dy = dy_bp / 10000.0
    price = bond.price_from_ytm(ytm)
    d_mod = modified_duration(bond, ytm)
    conv = convexity(bond, ytm)

    dur_effect = -d_mod * dy * price
    conv_effect = 0.5 * conv * dy**2 * price
    total = dur_effect + conv_effect

    new_price = bond.price_from_ytm(ytm + dy)
    actual = new_price - price

    return {
        "duration_effect": dur_effect,
        "convexity_effect": conv_effect,
        "total_estimate": total,
        "actual_change": actual,
    }
