#!/usr/bin/env python3
"""
Bond Analysis Example — ratecurves
===================================
Compare bonds, compute key rate durations, and estimate P&L under scenarios.
"""

from ratecurves import (
    YieldCurve,
    Bond,
    BondPortfolio,
    bootstrap_from_par_rates,
    modified_duration,
    convexity,
    key_rate_durations,
    price_change_estimate,
)
import numpy as np

print("=" * 60)
print("  ratecurves — Bond Analysis Demo")
print("=" * 60)

# Build curve
mats = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
pars = [0.053, 0.052, 0.050, 0.047, 0.045, 0.043, 0.042, 0.041, 0.040, 0.039]
curve = bootstrap_from_par_rates(mats, pars)

# Define a portfolio of bonds
bonds = [
    Bond(coupon_rate=0.04750, maturity=2, freq=2),   # 2Y Note
    Bond(coupon_rate=0.04500, maturity=5, freq=2),   # 5Y Note
    Bond(coupon_rate=0.04125, maturity=10, freq=2),  # 10Y Note
    Bond(coupon_rate=0.03750, maturity=30, freq=2),  # 30Y Bond
]
labels = ["2Y Note", "5Y Note", "10Y Note", "30Y Bond"]

print(f"\n{'Bond':<12} {'Price':>8} {'YTM':>8} {'ModDur':>8} {'Convex':>8} {'DV01':>8}")
print("-" * 60)
for label, bond in zip(labels, bonds):
    price = bond.price_from_curve(curve)
    ytm = bond.ytm(price)
    d_mod = modified_duration(bond, ytm)
    cvx = convexity(bond, ytm)
    from ratecurves import dv01
    d01 = dv01(bond, ytm)
    print(f"{label:<12} {price:>8.3f} {ytm:>7.3%} {d_mod:>8.3f} {cvx:>8.1f} {d01:>8.4f}")

# Key Rate Durations for the 10Y note
print("\n\nKey Rate Durations — 10Y Note:")
print("-" * 40)
krd = key_rate_durations(bonds[2], curve)
for km, krd_val in krd.items():
    bar = "█" * int(abs(krd_val) * 10)
    print(f"  {km:>4.0f}Y : {krd_val:>7.4f}  {bar}")

# Duration + Convexity price estimation
print("\n\nPrice Change Estimates — 10Y Note:")
print("-" * 50)
price_10y = bonds[2].price_from_curve(curve)
ytm_10y = bonds[2].ytm(price_10y)
for shock_bp in [-100, -50, -25, 25, 50, 100]:
    est = price_change_estimate(bonds[2], ytm_10y, shock_bp)
    err = est["total_estimate"] - est["actual_change"]
    print(
        f"  {shock_bp:>+4d}bp: "
        f"Dur={est['duration_effect']:>+7.3f}  "
        f"Cvx={est['convexity_effect']:>+6.3f}  "
        f"Total={est['total_estimate']:>+7.3f}  "
        f"Actual={est['actual_change']:>+7.3f}  "
        f"Error={err:>+6.3f}"
    )

# Portfolio
print("\n\nPortfolio Analysis:")
print("-" * 40)
portfolio = BondPortfolio(bonds, quantities=[5, 3, 2, 1])
total_val = portfolio.total_value(curve)
print(f"  Total MV: {total_val:,.2f}")
total_val_up = portfolio.total_value(curve.shift(25))
print(f"  MV after +25bp: {total_val_up:,.2f}")
print(f"  P&L: {total_val_up - total_val:,.2f}")

print(f"\n{'=' * 60}")
