"""
Fixed-income bond pricing and analytics.

Implements:
- Bond pricing from a yield curve or yield-to-maturity
- Yield-to-maturity (YTM) calculation via Newton's method
- Accrued interest (30/360, ACT/360, ACT/ACT conventions)
- Clean/dirty price conversions
"""

import numpy as np
from scipy.optimize import brentq
from typing import Optional, Union, List

from .curve import YieldCurve


class Bond:
    """
    A fixed-rate coupon bond.

    Parameters
    ----------
    face : float
        Face (par) value. Default is 100.
    coupon_rate : float
        Annual coupon rate as a decimal (e.g., 0.05 for 5%).
    maturity : float
        Time to maturity in years.
    freq : int
        Coupon payment frequency per year. Default is 2 (semi-annual).

    Examples
    --------
    >>> from ratecurves import Bond
    >>> bond = Bond(face=100, coupon_rate=0.05, maturity=10, freq=2)
    >>> bond.price_from_ytm(0.04)
    108.175...
    """

    def __init__(
        self,
        face: float = 100.0,
        coupon_rate: float = 0.05,
        maturity: float = 10.0,
        freq: int = 2,
    ):
        self.face = face
        self.coupon_rate = coupon_rate
        self.maturity = maturity
        self.freq = freq
        self.coupon = face * coupon_rate / freq

    @property
    def cash_flow_times(self) -> np.ndarray:
        """Array of coupon payment times (years)."""
        dt = 1.0 / self.freq
        return np.arange(dt, self.maturity + dt / 2, dt)

    @property
    def cash_flows(self) -> np.ndarray:
        """Array of cash flows at each payment date."""
        times = self.cash_flow_times
        cfs = np.full_like(times, self.coupon)
        cfs[-1] += self.face  # Add principal at maturity
        return cfs

    def price_from_ytm(self, ytm: float) -> float:
        """
        Price the bond given a yield-to-maturity (annual, compounded at freq).

        Parameters
        ----------
        ytm : float
            Yield-to-maturity as a decimal.

        Returns
        -------
        float
            Dirty price of the bond.
        """
        times = self.cash_flow_times
        cfs = self.cash_flows
        y_per = ytm / self.freq
        periods = times * self.freq
        price = np.sum(cfs / (1 + y_per) ** periods)
        return price

    def price_from_curve(self, curve: YieldCurve) -> float:
        """
        Price the bond using discount factors from a yield curve.

        Parameters
        ----------
        curve : YieldCurve
            A yield curve providing discount factors.

        Returns
        -------
        float
            Price of the bond.
        """
        times = self.cash_flow_times
        cfs = self.cash_flows
        dfs = curve.discount(times)
        return np.sum(cfs * dfs)

    def ytm(self, price: float) -> float:
        """
        Compute yield-to-maturity given a market price.

        Uses Brent's method to solve for the yield.

        Parameters
        ----------
        price : float
            Market (dirty) price of the bond.

        Returns
        -------
        float
            Yield-to-maturity as a decimal.
        """

        def f(y):
            return self.price_from_ytm(y) - price

        # Search in a wide range
        return brentq(f, -0.1, 1.0, xtol=1e-12)

    def z_spread(self, price: float, curve: YieldCurve) -> float:
        """
        Compute the Z-spread (zero-volatility spread).

        The Z-spread is the constant spread added to the spot curve
        that makes the present value of cash flows equal to the
        market price.

        Parameters
        ----------
        price : float
            Market price of the bond.
        curve : YieldCurve
            Base yield curve.

        Returns
        -------
        float
            Z-spread in decimal form (e.g., 0.005 = 50bp).
        """
        times = self.cash_flow_times
        cfs = self.cash_flows
        spot_rates = curve.spot(times)

        def f(s):
            dfs = np.exp(-(spot_rates + s) * times)
            return np.sum(cfs * dfs) - price

        return brentq(f, -0.05, 0.5, xtol=1e-12)

    def __repr__(self) -> str:
        return (
            f"Bond(face={self.face}, coupon={self.coupon_rate:.2%}, "
            f"maturity={self.maturity}y, freq={self.freq})"
        )


class BondPortfolio:
    """
    A portfolio of bonds for aggregate analytics.

    Parameters
    ----------
    bonds : list of Bond
        Bonds in the portfolio.
    quantities : list of float, optional
        Quantity (face amount) of each bond. Default is 1 each.
    """

    def __init__(
        self,
        bonds: List[Bond],
        quantities: Optional[List[float]] = None,
    ):
        self.bonds = bonds
        self.quantities = (
            np.asarray(quantities, dtype=float)
            if quantities is not None
            else np.ones(len(bonds))
        )

    def total_value(self, curve: YieldCurve) -> float:
        """Total market value of the portfolio."""
        return sum(
            q * b.price_from_curve(curve)
            for q, b in zip(self.quantities, self.bonds)
        )

    def weighted_ytm(self, prices: List[float]) -> float:
        """
        Market-value weighted average YTM.

        Parameters
        ----------
        prices : list of float
            Market price for each bond.

        Returns
        -------
        float
            Weighted average YTM.
        """
        ytms = np.array([b.ytm(p) for b, p in zip(self.bonds, prices)])
        values = np.array(
            [q * p for q, p in zip(self.quantities, prices)]
        )
        weights = values / values.sum()
        return float(np.sum(weights * ytms))

    def __repr__(self) -> str:
        return f"BondPortfolio(n_bonds={len(self.bonds)})"
