"""Tests for bond pricing, YTM, and risk metrics."""

import numpy as np
import pytest
from ratecurves.bond import Bond, BondPortfolio
from ratecurves.curve import YieldCurve
from ratecurves.risk import (
    macaulay_duration,
    modified_duration,
    effective_duration,
    dv01,
    convexity,
    key_rate_durations,
    price_change_estimate,
)


class TestBond:

    def setup_method(self):
        self.bond = Bond(face=100, coupon_rate=0.05, maturity=10, freq=2)

    def test_price_at_par(self):
        """Bond priced at its coupon rate should be at par."""
        price = self.bond.price_from_ytm(0.05)
        assert abs(price - 100.0) < 0.01

    def test_price_premium(self):
        """Bond with YTM < coupon should trade at premium."""
        price = self.bond.price_from_ytm(0.03)
        assert price > 100.0

    def test_price_discount(self):
        """Bond with YTM > coupon should trade at discount."""
        price = self.bond.price_from_ytm(0.07)
        assert price < 100.0

    def test_ytm_roundtrip(self):
        """price_from_ytm and ytm should be inverses."""
        ytm_in = 0.045
        price = self.bond.price_from_ytm(ytm_in)
        ytm_out = self.bond.ytm(price)
        assert abs(ytm_in - ytm_out) < 1e-10

    def test_price_from_curve(self):
        """Price from a flat curve should match YTM pricing."""
        rate = 0.045
        curve = YieldCurve(
            [0.5, 1, 2, 5, 10, 30],
            [rate] * 6,
        )
        # Prices won't exactly match because curve uses continuous
        # compounding while YTM uses semi-annual, but should be close
        p_curve = self.bond.price_from_curve(curve)
        assert 95 < p_curve < 115

    def test_z_spread(self):
        """Z-spread for a par bond on its curve should be ~0."""
        curve = YieldCurve(
            [0.5, 1, 2, 5, 10],
            [0.05, 0.05, 0.05, 0.05, 0.05],
        )
        price = self.bond.price_from_curve(curve)
        spread = self.bond.z_spread(price, curve)
        assert abs(spread) < 0.001

    def test_cash_flows(self):
        """Should have correct number of cash flows."""
        cfs = self.bond.cash_flows
        assert len(cfs) == 20  # 10 years * 2 coupons/year
        # Last CF includes principal
        assert cfs[-1] == 2.5 + 100.0


class TestRiskMetrics:

    def setup_method(self):
        self.bond = Bond(face=100, coupon_rate=0.05, maturity=10, freq=2)
        self.ytm = 0.05

    def test_macaulay_duration_range(self):
        """Macaulay duration should be less than maturity."""
        d = macaulay_duration(self.bond, self.ytm)
        assert 0 < d < self.bond.maturity

    def test_modified_less_than_macaulay(self):
        """Modified duration should be less than Macaulay."""
        d_mac = macaulay_duration(self.bond, self.ytm)
        d_mod = modified_duration(self.bond, self.ytm)
        assert d_mod < d_mac

    def test_duration_increases_with_maturity(self):
        """Longer maturity should generally mean higher duration."""
        bond_5y = Bond(coupon_rate=0.05, maturity=5)
        bond_30y = Bond(coupon_rate=0.05, maturity=30)
        d5 = modified_duration(bond_5y, 0.05)
        d30 = modified_duration(bond_30y, 0.05)
        assert d30 > d5

    def test_zero_coupon_duration(self):
        """Zero-coupon bond: Macaulay duration = maturity."""
        zc = Bond(coupon_rate=0.0, maturity=5, freq=2)
        # For a zero coupon bond with semi-annual freq,
        # the only CF is at maturity
        d = macaulay_duration(zc, 0.05)
        assert abs(d - 5.0) < 0.01

    def test_dv01_positive(self):
        """DV01 should be positive."""
        d = dv01(self.bond, self.ytm)
        assert d > 0

    def test_convexity_positive(self):
        """Convexity should be positive for a plain bond."""
        c = convexity(self.bond, self.ytm)
        assert c > 0

    def test_effective_duration(self):
        """Effective duration from curve should be close to modified."""
        curve = YieldCurve(
            [0.5, 1, 2, 5, 10, 30],
            [0.05] * 6,
        )
        d_eff = effective_duration(self.bond, curve)
        d_mod = modified_duration(self.bond, self.ytm)
        assert abs(d_eff - d_mod) < 1.0

    def test_key_rate_durations_sum(self):
        """Sum of KRDs should approximate effective duration."""
        curve = YieldCurve(
            [0.5, 1, 2, 3, 5, 7, 10, 20, 30],
            [0.05] * 9,
        )
        krd = key_rate_durations(self.bond, curve)
        krd_sum = sum(krd.values())
        d_eff = effective_duration(self.bond, curve)
        assert abs(krd_sum - d_eff) < 1.0

    def test_price_change_estimate(self):
        """Duration+convexity estimate should be close to actual."""
        result = price_change_estimate(self.bond, 0.05, dy_bp=50)
        assert abs(result["total_estimate"] - result["actual_change"]) < 0.1


class TestBondPortfolio:

    def test_portfolio_value(self):
        bond1 = Bond(coupon_rate=0.04, maturity=5)
        bond2 = Bond(coupon_rate=0.05, maturity=10)
        portfolio = BondPortfolio([bond1, bond2], [2, 1])
        curve = YieldCurve([1, 5, 10, 30], [0.04] * 4)
        value = portfolio.total_value(curve)
        assert value > 200  # 2 bonds + 1 bond
