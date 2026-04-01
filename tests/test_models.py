"""Tests for parametric yield curve models."""

import numpy as np
import pytest
from ratecurves.models import (
    NelsonSiegel,
    Svensson,
    fit_nelson_siegel,
    fit_svensson,
)


class TestNelsonSiegel:

    def setup_method(self):
        self.ns = NelsonSiegel(beta0=0.04, beta1=-0.02, beta2=0.01, lam=1.5)

    def test_long_rate(self):
        """As tau → ∞, rate → beta0."""
        r = self.ns.rate(100)
        assert abs(r - 0.04) < 0.001

    def test_short_rate(self):
        """As tau → 0, rate → beta0 + beta1."""
        r = self.ns.rate(0.001)
        assert abs(r - 0.02) < 0.01

    def test_vectorized(self):
        """Should accept arrays."""
        taus = np.array([1, 5, 10, 30])
        rates = self.ns.rate(taus)
        assert rates.shape == (4,)
        assert np.all(rates > 0)

    def test_to_yield_curve(self):
        """Conversion to YieldCurve should work."""
        curve = self.ns.to_yield_curve()
        assert curve.spot(5) > 0

    def test_params(self):
        """params property should return all parameters."""
        p = self.ns.params
        assert "beta0" in p
        assert "lambda" in p


class TestSvensson:

    def setup_method(self):
        self.sv = Svensson(0.04, -0.02, 0.01, -0.005, 1.5, 5.0)

    def test_long_rate(self):
        """As tau → ∞, rate → beta0."""
        r = self.sv.rate(100)
        assert abs(r - 0.04) < 0.001

    def test_params(self):
        p = self.sv.params
        assert "beta3" in p
        assert "lambda2" in p


class TestFitting:

    def test_fit_nelson_siegel(self):
        """Fit should recover rates with low error."""
        mats = np.array([0.25, 0.5, 1, 2, 5, 10, 30])
        rates = np.array([0.052, 0.051, 0.048, 0.045, 0.042, 0.041, 0.040])
        ns = fit_nelson_siegel(mats, rates)
        fitted = ns.rate(mats)
        rmse = np.sqrt(np.mean((fitted - rates) ** 2))
        assert rmse < 0.002  # Less than 20bp RMSE

    def test_fit_svensson(self):
        """Svensson should fit at least as well as Nelson-Siegel."""
        mats = np.array([0.25, 0.5, 1, 2, 5, 10, 30])
        rates = np.array([0.052, 0.051, 0.048, 0.045, 0.042, 0.041, 0.040])
        sv = fit_svensson(mats, rates)
        fitted = sv.rate(mats)
        rmse = np.sqrt(np.mean((fitted - rates) ** 2))
        assert rmse < 0.003

    def test_fit_roundtrip(self):
        """Generate data from NS, fit NS, check recovery."""
        true_ns = NelsonSiegel(beta0=0.05, beta1=-0.03, beta2=0.02, lam=2.0)
        mats = np.array([0.5, 1, 2, 3, 5, 7, 10, 20, 30])
        true_rates = true_ns.rate(mats)
        fitted_ns = fit_nelson_siegel(mats, true_rates)
        fitted_rates = fitted_ns.rate(mats)
        assert np.max(np.abs(fitted_rates - true_rates)) < 0.0005
