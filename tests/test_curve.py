"""Tests for curve construction, bootstrapping, and interpolation."""

import numpy as np
import pytest
from ratecurves.curve import YieldCurve, bootstrap_from_par_rates, bootstrap_from_instruments


class TestYieldCurve:

    def setup_method(self):
        self.mats = np.array([0.25, 0.5, 1, 2, 5, 10, 30])
        self.rates = np.array([0.052, 0.051, 0.048, 0.045, 0.042, 0.041, 0.040])
        self.curve = YieldCurve(self.mats, self.rates)

    def test_spot_at_data_points(self):
        """Interpolated rates should match at input points (cubic)."""
        for m, r in zip(self.mats, self.rates):
            assert abs(self.curve.spot(m) - r) < 1e-10

    def test_spot_between_points(self):
        """Interpolated rate at 7Y should be between 10Y and 5Y."""
        r7 = self.curve.spot(7)
        assert 0.040 <= r7 <= 0.042

    def test_discount_at_zero(self):
        """Discount factor should approach 1 as t → 0."""
        df = self.curve.discount(0.001)
        assert abs(df - 1.0) < 0.001

    def test_discount_decreasing(self):
        """Discount factors should decrease with maturity."""
        dfs = self.curve.discount(self.mats)
        assert np.all(np.diff(dfs) < 0)

    def test_forward_rate_positive(self):
        """Forward rates should be positive for reasonable curves."""
        fwd = self.curve.forward(1, 5)
        assert fwd > 0

    def test_forward_consistency(self):
        """Forward rate should be consistent with spot rates."""
        t1, t2 = 2.0, 5.0
        r1 = self.curve.spot(t1)
        r2 = self.curve.spot(t2)
        fwd = self.curve.forward(t1, t2)
        expected = (r2 * t2 - r1 * t1) / (t2 - t1)
        assert abs(fwd - expected) < 1e-12

    def test_forward_t2_gt_t1(self):
        """forward() should raise if t2 <= t1."""
        with pytest.raises(ValueError):
            self.curve.forward(5, 2)

    def test_par_rate_at_par(self):
        """Par rate should reproduce par pricing."""
        par = self.curve.par_rate(10, freq=2)
        # A bond priced at par rate should have price ≈ 1
        dt = 0.5
        times = np.arange(dt, 10 + dt / 2, dt)
        dfs = self.curve.discount(times)
        price = (par / 2) * np.sum(dfs) + self.curve.discount(10)
        assert abs(price - 1.0) < 1e-6

    def test_shift(self):
        """Parallel shift should add constant to all rates."""
        shifted = self.curve.shift(10)  # +10bp
        for m in self.mats:
            diff = shifted.spot(m) - self.curve.spot(m)
            assert abs(diff - 0.001) < 1e-6

    def test_key_rate_shift(self):
        """Key rate shift should affect nearby maturities most."""
        shifted = self.curve.key_rate_shift(5, bp=10, width=2)
        # 5Y should be most affected
        diff_5 = shifted.spot(5) - self.curve.spot(5)
        diff_1 = shifted.spot(1) - self.curve.spot(1)
        assert diff_5 > diff_1

    def test_linear_interpolation(self):
        """Linear interpolation should work."""
        curve_lin = YieldCurve(self.mats, self.rates, method="linear")
        r = curve_lin.spot(3)
        assert 0.03 < r < 0.05

    def test_log_linear_interpolation(self):
        """Log-linear interpolation should work."""
        curve_ll = YieldCurve(self.mats, self.rates, method="log_linear")
        r = curve_ll.spot(3)
        assert 0.03 < r < 0.05

    def test_invalid_method(self):
        """Invalid method should raise ValueError."""
        with pytest.raises(ValueError):
            YieldCurve(self.mats, self.rates, method="invalid")

    def test_mismatched_lengths(self):
        """Mismatched arrays should raise ValueError."""
        with pytest.raises(ValueError):
            YieldCurve([1, 2], [0.04])

    def test_repr(self):
        """repr should be informative."""
        r = repr(self.curve)
        assert "YieldCurve" in r
        assert "cubic" in r


class TestBootstrap:

    def test_bootstrap_par_rates(self):
        """Bootstrapping should produce a valid curve."""
        mats = [0.5, 1, 2, 3, 5, 7, 10]
        pars = [0.052, 0.050, 0.047, 0.045, 0.043, 0.042, 0.041]
        curve = bootstrap_from_par_rates(mats, pars)
        assert len(curve.maturities) == 7
        # Short end: zero ≈ par for short maturities
        assert abs(curve.spot(0.5) - 0.052) < 0.005
        # All rates should be positive
        assert np.all(curve.zero_rates > 0)

    def test_bootstrap_flat_curve(self):
        """Flat par curve should produce flat zero curve."""
        mats = [1, 2, 5, 10]
        pars = [0.05, 0.05, 0.05, 0.05]
        curve = bootstrap_from_par_rates(mats, pars)
        # Should be close to flat
        for m in mats:
            assert abs(curve.spot(m) - 0.05) < 0.002

    def test_bootstrap_from_instruments(self):
        """Mixed instrument bootstrapping should work."""
        curve = bootstrap_from_instruments(
            tbill_maturities=[0.25, 0.5],
            tbill_rates=[0.052, 0.051],
            bond_maturities=[2, 5, 10],
            bond_coupons=[0.045, 0.043, 0.041],
            bond_prices=[100.5, 101.2, 102.0],
        )
        assert len(curve.maturities) == 5
        assert np.all(curve.zero_rates > 0)
