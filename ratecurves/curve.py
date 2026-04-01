"""
Yield curve construction, bootstrapping, and interpolation.

This module implements:
- Bootstrapping zero-coupon yield curves from par rates
- Multiple interpolation methods (linear, cubic spline, log-linear discount)
- Forward rate extraction from spot curves
- Discount factor computation
"""

import numpy as np
from scipy.interpolate import CubicSpline
from typing import Optional, List, Tuple, Union


class YieldCurve:
    """
    A yield curve built from a set of maturities and zero (spot) rates.

    Supports interpolation, discount factor computation, forward rate
    extraction, and parallel/key-rate shifts for risk analysis.

    Parameters
    ----------
    maturities : array-like
        Maturities in years (e.g., [0.25, 0.5, 1, 2, 5, 10, 30]).
    zero_rates : array-like
        Continuously compounded zero (spot) rates corresponding to
        each maturity (as decimals, e.g., 0.05 for 5%).
    method : str, optional
        Interpolation method. One of 'linear', 'cubic', 'log_linear'.
        Default is 'cubic'.

    Examples
    --------
    >>> from ratecurves import YieldCurve
    >>> maturities = [0.25, 0.5, 1, 2, 5, 10, 30]
    >>> rates = [0.052, 0.051, 0.048, 0.045, 0.042, 0.041, 0.040]
    >>> curve = YieldCurve(maturities, rates)
    >>> curve.spot(7)  # interpolated 7-year spot rate
    0.0414...
    """

    def __init__(
        self,
        maturities: Union[List[float], np.ndarray],
        zero_rates: Union[List[float], np.ndarray],
        method: str = "cubic",
    ):
        self.maturities = np.asarray(maturities, dtype=float)
        self.zero_rates = np.asarray(zero_rates, dtype=float)

        if len(self.maturities) != len(self.zero_rates):
            raise ValueError("maturities and zero_rates must have the same length.")
        if len(self.maturities) < 2:
            raise ValueError("At least 2 data points are required.")
        if np.any(self.maturities <= 0):
            raise ValueError("All maturities must be positive.")

        sorted_idx = np.argsort(self.maturities)
        self.maturities = self.maturities[sorted_idx]
        self.zero_rates = self.zero_rates[sorted_idx]

        self.method = method
        self._build_interpolator()

    def _build_interpolator(self):
        """Build the interpolation function based on the chosen method."""
        if self.method == "linear":
            self._interp = lambda t: np.interp(t, self.maturities, self.zero_rates)
        elif self.method == "cubic":
            self._cs = CubicSpline(
                self.maturities, self.zero_rates, bc_type="natural"
            )
            self._interp = self._cs
        elif self.method == "log_linear":
            # Log-linear interpolation on discount factors
            log_df = -self.maturities * self.zero_rates  # ln(DF)
            self._cs_logdf = CubicSpline(
                self.maturities, log_df, bc_type="natural"
            )

            def _log_linear_interp(t):
                t = np.asarray(t, dtype=float)
                log_df_t = np.asarray(self._cs_logdf(t), dtype=float)
                with np.errstate(divide="ignore", invalid="ignore"):
                    rate = np.where(t > 0, -log_df_t / t, self.zero_rates[0])
                rate = np.asarray(rate, dtype=float)
                return float(rate) if rate.ndim == 0 else rate

            self._interp = _log_linear_interp
        else:
            raise ValueError(
                f"Unknown method '{self.method}'. "
                "Choose from 'linear', 'cubic', 'log_linear'."
            )

    def spot(self, t: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """
        Interpolated zero (spot) rate at maturity t.

        Parameters
        ----------
        t : float or array-like
            Maturity in years.

        Returns
        -------
        float or ndarray
            Continuously compounded zero rate(s).
        """
        t = np.asarray(t, dtype=float)
        result = np.asarray(self._interp(t), dtype=float)
        return float(result) if result.ndim == 0 else result

    def discount(self, t: Union[float, np.ndarray]) -> Union[float, np.ndarray]:
        """
        Discount factor at maturity t: DF(t) = exp(-r(t) * t).

        Parameters
        ----------
        t : float or array-like
            Maturity in years.

        Returns
        -------
        float or ndarray
            Discount factor(s).
        """
        t = np.asarray(t, dtype=float)
        r = self.spot(t)
        df = np.exp(-r * t)
        return float(df) if df.ndim == 0 else df

    def forward(
        self, t1: float, t2: float
    ) -> float:
        """
        Continuously compounded forward rate between t1 and t2.

        f(t1,t2) = [r(t2)*t2 - r(t1)*t1] / (t2 - t1)

        Parameters
        ----------
        t1 : float
            Start of forward period (years).
        t2 : float
            End of forward period (years).

        Returns
        -------
        float
            Forward rate.
        """
        if t2 <= t1:
            raise ValueError("t2 must be greater than t1.")
        r1 = self.spot(t1)
        r2 = self.spot(t2)
        return (r2 * t2 - r1 * t1) / (t2 - t1)

    def forward_curve(
        self,
        dt: float = 0.25,
        max_t: Optional[float] = None,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Compute the instantaneous forward rate curve.

        Parameters
        ----------
        dt : float
            Step size for the forward rate approximation (years).
        max_t : float, optional
            Maximum maturity. Defaults to max observed maturity.

        Returns
        -------
        tuple of (ndarray, ndarray)
            (maturities, forward_rates)
        """
        if max_t is None:
            max_t = self.maturities[-1]
        ts = np.arange(dt, max_t + dt / 2, dt)
        fwds = np.array([self.forward(t - dt / 2, t + dt / 2) for t in ts])
        return ts, fwds

    def par_rate(self, maturity: float, freq: int = 2) -> float:
        """
        Par coupon rate for a bond maturing at given maturity.

        The par rate c satisfies:
        1 = c/freq * sum(DF(t_i)) + DF(T)

        Parameters
        ----------
        maturity : float
            Bond maturity in years.
        freq : int
            Coupon frequency per year. Default is 2 (semi-annual).

        Returns
        -------
        float
            Par coupon rate (as decimal).
        """
        dt = 1.0 / freq
        times = np.arange(dt, maturity + dt / 2, dt)
        dfs = self.discount(times)
        annuity = np.sum(dfs) / freq
        df_T = self.discount(maturity)
        return (1.0 - df_T) / annuity

    def shift(self, bp: float) -> "YieldCurve":
        """
        Return a new curve shifted in parallel by `bp` basis points.

        Parameters
        ----------
        bp : float
            Shift in basis points (e.g., 1 = +1bp).

        Returns
        -------
        YieldCurve
            New curve with shifted rates.
        """
        shift_dec = bp / 10000.0
        return YieldCurve(
            self.maturities.copy(),
            self.zero_rates + shift_dec,
            method=self.method,
        )

    def key_rate_shift(
        self, target_maturity: float, bp: float = 1.0, width: float = 1.0
    ) -> "YieldCurve":
        """
        Return a new curve with a localized (key-rate) shift.

        The shift is a triangular bump centered at target_maturity
        with half-width `width` years and peak magnitude `bp` basis points.

        Parameters
        ----------
        target_maturity : float
            Center of the key-rate shift (years).
        bp : float
            Peak shift in basis points.
        width : float
            Half-width of the triangular bump (years).

        Returns
        -------
        YieldCurve
            New curve with the localized shift.
        """
        shift_dec = bp / 10000.0
        bumps = np.zeros_like(self.zero_rates)
        for i, m in enumerate(self.maturities):
            dist = abs(m - target_maturity)
            if dist < width:
                bumps[i] = shift_dec * (1.0 - dist / width)
        return YieldCurve(
            self.maturities.copy(),
            self.zero_rates + bumps,
            method=self.method,
        )

    def __repr__(self) -> str:
        n = len(self.maturities)
        t_min, t_max = self.maturities[0], self.maturities[-1]
        return (
            f"YieldCurve(n={n}, range=[{t_min:.2f}, {t_max:.2f}]y, "
            f"method='{self.method}')"
        )


def bootstrap_from_par_rates(
    maturities: Union[List[float], np.ndarray],
    par_rates: Union[List[float], np.ndarray],
    freq: int = 2,
    method: str = "cubic",
) -> YieldCurve:
    """
    Bootstrap a zero-coupon yield curve from par (coupon) rates.

    Uses the standard bootstrapping procedure:
    1. For each maturity, solve for the zero rate such that a
       par bond (price = 100) is correctly priced using previously
       bootstrapped zero rates.

    Parameters
    ----------
    maturities : array-like
        Maturities in years for each par rate.
    par_rates : array-like
        Par coupon rates (as decimals, e.g., 0.05 for 5%).
    freq : int
        Coupon frequency per year. Default is 2 (semi-annual).
    method : str
        Interpolation method for the resulting curve.

    Returns
    -------
    YieldCurve
        Bootstrapped zero-coupon yield curve.

    Examples
    --------
    >>> from ratecurves import bootstrap_from_par_rates
    >>> mats = [0.5, 1, 2, 3, 5, 7, 10, 20, 30]
    >>> pars = [0.052, 0.050, 0.047, 0.045, 0.043, 0.042, 0.041, 0.040, 0.039]
    >>> curve = bootstrap_from_par_rates(mats, pars)
    >>> curve.spot(5)
    0.0429...
    """
    maturities = np.asarray(maturities, dtype=float)
    par_rates = np.asarray(par_rates, dtype=float)

    if len(maturities) != len(par_rates):
        raise ValueError("maturities and par_rates must have the same length.")

    sorted_idx = np.argsort(maturities)
    maturities = maturities[sorted_idx]
    par_rates = par_rates[sorted_idx]

    dt = 1.0 / freq
    zero_rates = np.zeros_like(maturities)

    # For each instrument, bootstrap the zero rate
    bootstrapped_t = []
    bootstrapped_r = []

    for k, (T, c) in enumerate(zip(maturities, par_rates)):
        coupon_times = np.arange(dt, T + dt / 2, dt)

        if len(coupon_times) == 0:
            # Zero-coupon instrument
            zero_rates[k] = par_rates[k]
            bootstrapped_t.append(T)
            bootstrapped_r.append(zero_rates[k])
            continue

        if len(coupon_times) == 1:
            # Single cash flow — zero rate = par rate (approximately)
            # P = (1 + c/freq) * exp(-r*T) = 1  =>  r = ln(1 + c/freq) / T
            zero_rates[k] = np.log(1.0 + c / freq) / T
            bootstrapped_t.append(T)
            bootstrapped_r.append(zero_rates[k])
            continue

        # Multi-period: strip known coupons using bootstrapped rates
        # Need to interpolate for intermediate times
        known_pv = 0.0
        for t_i in coupon_times[:-1]:
            # Find the zero rate for t_i by interpolating bootstrapped rates
            if len(bootstrapped_t) >= 2:
                r_i = np.interp(t_i, bootstrapped_t, bootstrapped_r)
            elif len(bootstrapped_t) == 1:
                r_i = bootstrapped_r[0]
            else:
                r_i = c  # fallback
            df_i = np.exp(-r_i * t_i)
            known_pv += (c / freq) * df_i

        # Solve for r(T):  (c/freq + 1) * exp(-r*T) = 1 - known_pv
        final_cf = c / freq + 1.0
        remaining = 1.0 - known_pv
        if remaining <= 0:
            raise ValueError(
                f"Bootstrap failed at T={T}: remaining PV is non-positive. "
                "Check that par rates are reasonable."
            )
        zero_rates[k] = -np.log(remaining / final_cf) / T
        bootstrapped_t.append(T)
        bootstrapped_r.append(zero_rates[k])

    return YieldCurve(maturities, zero_rates, method=method)


def bootstrap_from_instruments(
    tbill_maturities: Optional[Union[List[float], np.ndarray]] = None,
    tbill_rates: Optional[Union[List[float], np.ndarray]] = None,
    bond_maturities: Optional[Union[List[float], np.ndarray]] = None,
    bond_coupons: Optional[Union[List[float], np.ndarray]] = None,
    bond_prices: Optional[Union[List[float], np.ndarray]] = None,
    freq: int = 2,
    method: str = "cubic",
) -> YieldCurve:
    """
    Bootstrap from a mix of T-bills (zero-coupon) and coupon bonds.

    Parameters
    ----------
    tbill_maturities : array-like, optional
        T-bill maturities in years.
    tbill_rates : array-like, optional
        T-bill discount rates (annualized, as decimals).
    bond_maturities : array-like, optional
        Coupon bond maturities in years.
    bond_coupons : array-like, optional
        Annual coupon rates (as decimals).
    bond_prices : array-like, optional
        Clean prices (per 100 face value).
    freq : int
        Coupon frequency per year.
    method : str
        Interpolation method.

    Returns
    -------
    YieldCurve
        Bootstrapped zero-coupon yield curve.
    """
    bootstrapped_t = []
    bootstrapped_r = []

    # Step 1: T-bills → zero rates directly
    if tbill_maturities is not None and tbill_rates is not None:
        tbill_maturities = np.asarray(tbill_maturities, dtype=float)
        tbill_rates = np.asarray(tbill_rates, dtype=float)
        for T, y in zip(tbill_maturities, tbill_rates):
            # Convert discount rate to continuously compounded rate
            # Price = 100 * (1 - y * T/360)  (bank discount convention)
            # For simplicity, treat as: r_cc = -ln(1 - y*T) / T for T < 1
            # Or more directly, use simple → cc conversion:
            r_cc = -np.log(1.0 - y * T) / T if T <= 1 else y
            bootstrapped_t.append(T)
            bootstrapped_r.append(r_cc)

    # Step 2: Coupon bonds → strip and solve
    if bond_maturities is not None and bond_coupons is not None and bond_prices is not None:
        bond_maturities = np.asarray(bond_maturities, dtype=float)
        bond_coupons = np.asarray(bond_coupons, dtype=float)
        bond_prices = np.asarray(bond_prices, dtype=float)

        sorted_idx = np.argsort(bond_maturities)
        bond_maturities = bond_maturities[sorted_idx]
        bond_coupons = bond_coupons[sorted_idx]
        bond_prices = bond_prices[sorted_idx]

        dt = 1.0 / freq

        for T, c, P in zip(bond_maturities, bond_coupons, bond_prices):
            coupon_times = np.arange(dt, T + dt / 2, dt)
            coupon_amount = c * 100.0 / freq

            known_pv = 0.0
            for t_i in coupon_times[:-1]:
                if len(bootstrapped_t) >= 2:
                    r_i = np.interp(t_i, bootstrapped_t, bootstrapped_r)
                elif len(bootstrapped_t) == 1:
                    r_i = bootstrapped_r[0]
                else:
                    r_i = c
                df_i = np.exp(-r_i * t_i)
                known_pv += coupon_amount * df_i

            final_cf = coupon_amount + 100.0
            remaining = P - known_pv
            if remaining <= 0:
                raise ValueError(
                    f"Bootstrap failed at T={T}: remaining PV non-positive."
                )
            r_T = -np.log(remaining / final_cf) / T
            bootstrapped_t.append(T)
            bootstrapped_r.append(r_T)

    if len(bootstrapped_t) < 2:
        raise ValueError("Need at least 2 instruments to build a curve.")

    sorted_idx = np.argsort(bootstrapped_t)
    mats = np.array(bootstrapped_t)[sorted_idx]
    rates = np.array(bootstrapped_r)[sorted_idx]

    return YieldCurve(mats, rates, method=method)
