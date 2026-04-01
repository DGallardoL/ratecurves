"""
Parametric yield curve models.

Implements:
- Nelson-Siegel (1987) model
- Nelson-Siegel-Svensson (1994) extended model
- Calibration via least-squares fitting to market data
"""

import numpy as np
from scipy.optimize import minimize
from typing import Optional, Tuple, Union, List, Dict

from .curve import YieldCurve


class NelsonSiegel:
    """
    Nelson-Siegel (1987) parametric yield curve model.

    y(τ) = β₀ + β₁·[(1 - e^(-τ/λ)) / (τ/λ)]
              + β₂·[(1 - e^(-τ/λ)) / (τ/λ) - e^(-τ/λ)]

    Parameters
    ----------
    beta0 : float
        Long-term rate (level).
    beta1 : float
        Short-term component (slope).
    beta2 : float
        Medium-term component (curvature).
    lam : float
        Decay parameter λ (controls hump location).

    Examples
    --------
    >>> from ratecurves.models import NelsonSiegel
    >>> ns = NelsonSiegel(beta0=0.04, beta1=-0.02, beta2=0.01, lam=1.5)
    >>> ns.rate(5)
    0.0367...
    """

    def __init__(self, beta0: float, beta1: float, beta2: float, lam: float):
        self.beta0 = beta0
        self.beta1 = beta1
        self.beta2 = beta2
        self.lam = lam

    def rate(self, tau: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """
        Compute the zero rate at maturity tau.

        Parameters
        ----------
        tau : float or ndarray
            Maturity/maturities in years.

        Returns
        -------
        float or ndarray
            Zero rate(s).
        """
        tau = np.asarray(tau, dtype=float)
        x = tau / self.lam
        # Avoid division by zero
        with np.errstate(divide="ignore", invalid="ignore"):
            factor1 = np.where(x > 1e-10, (1 - np.exp(-x)) / x, 1.0)
            factor2 = factor1 - np.exp(-x)

        result = self.beta0 + self.beta1 * factor1 + self.beta2 * factor2
        return float(result) if result.ndim == 0 else result

    def to_yield_curve(
        self,
        maturities: Optional[np.ndarray] = None,
        method: str = "cubic",
    ) -> YieldCurve:
        """
        Convert to a YieldCurve object by evaluating at given maturities.

        Parameters
        ----------
        maturities : ndarray, optional
            Maturities to evaluate. Default: standard tenors.
        method : str
            Interpolation method for the resulting YieldCurve.

        Returns
        -------
        YieldCurve
        """
        if maturities is None:
            maturities = np.array(
                [0.25, 0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30]
            )
        rates = self.rate(maturities)
        return YieldCurve(maturities, rates, method=method)

    @property
    def params(self) -> Dict[str, float]:
        """Return model parameters as a dictionary."""
        return {
            "beta0": self.beta0,
            "beta1": self.beta1,
            "beta2": self.beta2,
            "lambda": self.lam,
        }

    def __repr__(self) -> str:
        return (
            f"NelsonSiegel(β₀={self.beta0:.4f}, β₁={self.beta1:.4f}, "
            f"β₂={self.beta2:.4f}, λ={self.lam:.4f})"
        )


class Svensson:
    """
    Nelson-Siegel-Svensson (1994) extended model.

    Adds a second hump term to Nelson-Siegel:

    y(τ) = β₀ + β₁·[(1 - e^(-τ/λ₁)) / (τ/λ₁)]
              + β₂·[(1 - e^(-τ/λ₁)) / (τ/λ₁) - e^(-τ/λ₁)]
              + β₃·[(1 - e^(-τ/λ₂)) / (τ/λ₂) - e^(-τ/λ₂)]

    Parameters
    ----------
    beta0 : float
        Long-term rate (level).
    beta1 : float
        Short-term component (slope).
    beta2 : float
        First medium-term component (curvature 1).
    beta3 : float
        Second medium-term component (curvature 2).
    lam1 : float
        First decay parameter.
    lam2 : float
        Second decay parameter.

    Examples
    --------
    >>> from ratecurves.models import Svensson
    >>> sv = Svensson(0.04, -0.02, 0.01, -0.005, 1.5, 5.0)
    >>> sv.rate(10)
    0.0378...
    """

    def __init__(
        self,
        beta0: float,
        beta1: float,
        beta2: float,
        beta3: float,
        lam1: float,
        lam2: float,
    ):
        self.beta0 = beta0
        self.beta1 = beta1
        self.beta2 = beta2
        self.beta3 = beta3
        self.lam1 = lam1
        self.lam2 = lam2

    def rate(self, tau: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """Compute zero rate(s) at maturity tau."""
        tau = np.asarray(tau, dtype=float)

        x1 = tau / self.lam1
        x2 = tau / self.lam2

        with np.errstate(divide="ignore", invalid="ignore"):
            f1 = np.where(x1 > 1e-10, (1 - np.exp(-x1)) / x1, 1.0)
            f2 = f1 - np.exp(-x1)
            f3_a = np.where(x2 > 1e-10, (1 - np.exp(-x2)) / x2, 1.0)
            f3 = f3_a - np.exp(-x2)

        result = (
            self.beta0
            + self.beta1 * f1
            + self.beta2 * f2
            + self.beta3 * f3
        )
        return float(result) if result.ndim == 0 else result

    def to_yield_curve(
        self,
        maturities: Optional[np.ndarray] = None,
        method: str = "cubic",
    ) -> YieldCurve:
        """Convert to a YieldCurve object."""
        if maturities is None:
            maturities = np.array(
                [0.25, 0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30]
            )
        rates = self.rate(maturities)
        return YieldCurve(maturities, rates, method=method)

    @property
    def params(self) -> Dict[str, float]:
        """Return model parameters as a dictionary."""
        return {
            "beta0": self.beta0,
            "beta1": self.beta1,
            "beta2": self.beta2,
            "beta3": self.beta3,
            "lambda1": self.lam1,
            "lambda2": self.lam2,
        }

    def __repr__(self) -> str:
        return (
            f"Svensson(β₀={self.beta0:.4f}, β₁={self.beta1:.4f}, "
            f"β₂={self.beta2:.4f}, β₃={self.beta3:.4f}, "
            f"λ₁={self.lam1:.4f}, λ₂={self.lam2:.4f})"
        )


def fit_nelson_siegel(
    maturities: Union[List[float], np.ndarray],
    market_rates: Union[List[float], np.ndarray],
    initial_guess: Optional[Tuple[float, ...]] = None,
) -> NelsonSiegel:
    """
    Fit a Nelson-Siegel model to market data via least squares.

    Parameters
    ----------
    maturities : array-like
        Observed maturities (years).
    market_rates : array-like
        Observed zero rates (decimals).
    initial_guess : tuple, optional
        Initial (beta0, beta1, beta2, lambda). Default is auto-estimated.

    Returns
    -------
    NelsonSiegel
        Fitted model.

    Examples
    --------
    >>> from ratecurves.models import fit_nelson_siegel
    >>> mats = [0.25, 0.5, 1, 2, 5, 10, 30]
    >>> rates = [0.052, 0.051, 0.048, 0.045, 0.042, 0.041, 0.040]
    >>> ns = fit_nelson_siegel(mats, rates)
    >>> print(ns)
    NelsonSiegel(...)
    """
    maturities = np.asarray(maturities, dtype=float)
    market_rates = np.asarray(market_rates, dtype=float)

    if initial_guess is None:
        # Heuristic initial guess
        b0 = market_rates[-1]  # long-term rate
        b1 = market_rates[0] - market_rates[-1]  # slope
        b2 = 0.0  # curvature
        lam = 2.0
        initial_guess = (b0, b1, b2, lam)

    def objective(params):
        b0, b1, b2, lam = params
        if lam <= 0.01:
            return 1e10
        model = NelsonSiegel(b0, b1, b2, lam)
        fitted = model.rate(maturities)
        return np.sum((fitted - market_rates) ** 2)

    result = minimize(
        objective,
        initial_guess,
        method="Nelder-Mead",
        options={"maxiter": 10000, "xatol": 1e-10, "fatol": 1e-12},
    )

    b0, b1, b2, lam = result.x
    return NelsonSiegel(b0, b1, b2, abs(lam))


def fit_svensson(
    maturities: Union[List[float], np.ndarray],
    market_rates: Union[List[float], np.ndarray],
    initial_guess: Optional[Tuple[float, ...]] = None,
) -> Svensson:
    """
    Fit a Nelson-Siegel-Svensson model to market data.

    Parameters
    ----------
    maturities : array-like
        Observed maturities (years).
    market_rates : array-like
        Observed zero rates (decimals).
    initial_guess : tuple, optional
        Initial (beta0, beta1, beta2, beta3, lambda1, lambda2).

    Returns
    -------
    Svensson
        Fitted model.
    """
    maturities = np.asarray(maturities, dtype=float)
    market_rates = np.asarray(market_rates, dtype=float)

    if initial_guess is None:
        b0 = market_rates[-1]
        b1 = market_rates[0] - market_rates[-1]
        b2 = 0.0
        b3 = 0.0
        lam1 = 1.5
        lam2 = 5.0
        initial_guess = (b0, b1, b2, b3, lam1, lam2)

    def objective(params):
        b0, b1, b2, b3, l1, l2 = params
        if l1 <= 0.01 or l2 <= 0.01:
            return 1e10
        model = Svensson(b0, b1, b2, b3, l1, l2)
        fitted = model.rate(maturities)
        return np.sum((fitted - market_rates) ** 2)

    result = minimize(
        objective,
        initial_guess,
        method="Nelder-Mead",
        options={"maxiter": 20000, "xatol": 1e-10, "fatol": 1e-12},
    )

    b0, b1, b2, b3, l1, l2 = result.x
    return Svensson(b0, b1, b2, b3, abs(l1), abs(l2))
