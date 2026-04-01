#!/usr/bin/env python3
"""
Parametric Model Fitting — ratecurves
======================================
Fit Nelson-Siegel and Svensson models to market data.
"""

import numpy as np
from ratecurves.models import (
    NelsonSiegel,
    Svensson,
    fit_nelson_siegel,
    fit_svensson,
)

print("=" * 60)
print("  ratecurves — Parametric Model Fitting Demo")
print("=" * 60)

# Market data (US Treasury CMT rates, example snapshot)
mats = np.array([0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30])
market_rates = np.array([
    0.0530, 0.0520, 0.0500, 0.0470, 0.0450,
    0.0430, 0.0420, 0.0410, 0.0400, 0.0390,
])

# Fit Nelson-Siegel
print("\n[1] Fitting Nelson-Siegel model...")
ns = fit_nelson_siegel(mats, market_rates)
print(f"    {ns}")
ns_fitted = ns.rate(mats)
ns_rmse = np.sqrt(np.mean((ns_fitted - market_rates) ** 2)) * 10000

print(f"\n    {'Tenor':>6} {'Market':>8} {'NS Fit':>8} {'Error(bp)':>10}")
print("    " + "-" * 36)
for m, mr, fr in zip(mats, market_rates, ns_fitted):
    err_bp = (fr - mr) * 10000
    print(f"    {m:>5.2f}Y {mr:>8.4%} {fr:>8.4%} {err_bp:>+9.2f}")
print(f"\n    RMSE: {ns_rmse:.2f} bp")

# Fit Svensson
print("\n[2] Fitting Svensson model...")
sv = fit_svensson(mats, market_rates)
print(f"    {sv}")
sv_fitted = sv.rate(mats)
sv_rmse = np.sqrt(np.mean((sv_fitted - market_rates) ** 2)) * 10000

print(f"\n    {'Tenor':>6} {'Market':>8} {'SV Fit':>8} {'Error(bp)':>10}")
print("    " + "-" * 36)
for m, mr, fr in zip(mats, market_rates, sv_fitted):
    err_bp = (fr - mr) * 10000
    print(f"    {m:>5.2f}Y {mr:>8.4%} {fr:>8.4%} {err_bp:>+9.2f}")
print(f"\n    RMSE: {sv_rmse:.2f} bp")

# Compare
print(f"\n[3] Comparison:")
print(f"    Nelson-Siegel RMSE : {ns_rmse:.2f} bp")
print(f"    Svensson RMSE      : {sv_rmse:.2f} bp")
improvement = (ns_rmse - sv_rmse) / ns_rmse * 100
print(f"    Svensson improvement: {improvement:.1f}%")

# Interpretation
params = ns.params
print(f"\n[4] Nelson-Siegel parameter interpretation:")
print(f"    β₀ = {params['beta0']:.4f}  (long-term rate)")
print(f"    β₁ = {params['beta1']:.4f}  (slope: {'inverted' if params['beta1'] > 0 else 'normal'})")
print(f"    β₂ = {params['beta2']:.4f}  (curvature: {'humped' if params['beta2'] > 0 else 'U-shaped'})")
print(f"    λ  = {params['lambda']:.4f}  (decay speed)")

print(f"\n{'=' * 60}")
