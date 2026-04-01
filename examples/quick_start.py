#!/usr/bin/env python3
"""
Quick Start — ratecurves
========================
Build a yield curve, price a bond, and compute risk metrics in under 30 lines.
"""

from ratecurves import (
    YieldCurve,
    Bond,
    bootstrap_from_par_rates,
    macaulay_duration,
    modified_duration,
    dv01,
    convexity,
)

print("=" * 60)
print("  ratecurves — Quick Start Demo")
print("=" * 60)

# 1. Build a yield curve from par rates
maturities = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
par_rates = [0.053, 0.052, 0.050, 0.047, 0.045, 0.043, 0.042, 0.041, 0.040, 0.039]

curve = bootstrap_from_par_rates(maturities, par_rates)
print(f"\n[1] Built curve: {curve}")

# 2. Query the curve
print(f"\n[2] Spot & forward rates:")
for t in [1, 2, 5, 10, 30]:
    print(f"    {t:>2}Y spot = {curve.spot(t):.4%}   DF = {curve.discount(t):.6f}")

print(f"\n    Forward 2Y→5Y = {curve.forward(2, 5):.4%}")
print(f"    Forward 5Y→10Y = {curve.forward(5, 10):.4%}")

# 3. Price a 10Y Treasury note
bond = Bond(face=100, coupon_rate=0.04125, maturity=10, freq=2)
price = bond.price_from_curve(curve)
ytm = bond.ytm(price)
print(f"\n[3] 10Y Note (4.125% coupon):")
print(f"    Price     = {price:.4f}")
print(f"    YTM       = {ytm:.4%}")

# 4. Risk metrics
d_mac = macaulay_duration(bond, ytm)
d_mod = modified_duration(bond, ytm)
d01 = dv01(bond, ytm)
cx = convexity(bond, ytm)

print(f"\n[4] Risk metrics:")
print(f"    Macaulay Duration  = {d_mac:.4f} years")
print(f"    Modified Duration  = {d_mod:.4f} years")
print(f"    DV01               = {d01:.4f}")
print(f"    Convexity          = {cx:.2f}")

# 5. Scenario: +50bp parallel shift
curve_up = curve.shift(50)
price_up = bond.price_from_curve(curve_up)
pnl = price_up - price
print(f"\n[5] Scenario — parallel +50bp shift:")
print(f"    New price = {price_up:.4f}")
print(f"    P&L       = {pnl:.4f} ({pnl/price:.2%})")

print(f"\n{'=' * 60}")
print("  Done! See the tutorial notebook for more examples.")
print("=" * 60)
