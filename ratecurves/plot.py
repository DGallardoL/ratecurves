"""
Visualization utilities for yield curves and risk metrics.

All functions return matplotlib Figure objects for easy customization.
"""

import numpy as np
import matplotlib.pyplot as plt
from typing import Optional, List, Dict, Tuple, Union

from .curve import YieldCurve
from .bond import Bond
from .risk import key_rate_durations, modified_duration


def plot_yield_curve(
    curve: YieldCurve,
    label: str = "Yield Curve",
    show_data_points: bool = True,
    show_forwards: bool = False,
    ax: Optional[plt.Axes] = None,
    **kwargs,
) -> plt.Figure:
    """
    Plot a yield curve (spot rates and optionally forward rates).

    Parameters
    ----------
    curve : YieldCurve
        The yield curve to plot.
    label : str
        Label for the spot curve.
    show_data_points : bool
        Whether to show the input data points as markers.
    show_forwards : bool
        Whether to also plot the forward rate curve.
    ax : matplotlib Axes, optional
        Axes to plot on. If None, a new figure is created.

    Returns
    -------
    matplotlib.Figure
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 5))
    else:
        fig = ax.get_figure()

    t_dense = np.linspace(
        curve.maturities[0], curve.maturities[-1], 200
    )
    rates = curve.spot(t_dense) * 100

    ax.plot(t_dense, rates, label=label, linewidth=2, **kwargs)

    if show_data_points:
        ax.scatter(
            curve.maturities,
            curve.zero_rates * 100,
            zorder=5,
            s=40,
            edgecolors="white",
            linewidths=0.5,
        )

    if show_forwards:
        ts, fwds = curve.forward_curve(dt=0.1)
        ax.plot(
            ts, fwds * 100, "--", alpha=0.7, label="Forward Rates"
        )

    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Rate (%)")
    ax.set_title("Yield Curve")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def plot_multiple_curves(
    curves: Dict[str, YieldCurve],
    title: str = "Yield Curves Comparison",
    ax: Optional[plt.Axes] = None,
) -> plt.Figure:
    """
    Plot multiple yield curves on the same axes.

    Parameters
    ----------
    curves : dict
        {label: YieldCurve} dictionary.
    title : str
        Plot title.
    ax : matplotlib Axes, optional

    Returns
    -------
    matplotlib.Figure
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 5))
    else:
        fig = ax.get_figure()

    for label, curve in curves.items():
        t_dense = np.linspace(
            curve.maturities[0], curve.maturities[-1], 200
        )
        rates = curve.spot(t_dense) * 100
        ax.plot(t_dense, rates, label=label, linewidth=1.5)

    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Rate (%)")
    ax.set_title(title)
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def plot_price_yield(
    bond: Bond,
    ytm_range: Optional[Tuple[float, float]] = None,
    current_ytm: Optional[float] = None,
    ax: Optional[plt.Axes] = None,
) -> plt.Figure:
    """
    Plot the price-yield relationship for a bond.

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    ytm_range : tuple, optional
        (min_ytm, max_ytm). Default is centered around coupon rate.
    current_ytm : float, optional
        If provided, marks the current yield on the plot.
    ax : matplotlib Axes, optional

    Returns
    -------
    matplotlib.Figure
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 5))
    else:
        fig = ax.get_figure()

    if ytm_range is None:
        center = bond.coupon_rate
        ytm_range = (max(0.001, center - 0.04), center + 0.04)

    ytms = np.linspace(ytm_range[0], ytm_range[1], 200)
    prices = [bond.price_from_ytm(y) for y in ytms]

    ax.plot(ytms * 100, prices, linewidth=2, label="Price-Yield")

    if current_ytm is not None:
        p = bond.price_from_ytm(current_ytm)
        ax.scatter(
            [current_ytm * 100], [p], color="red", s=80, zorder=5
        )
        ax.annotate(
            f"  YTM={current_ytm:.2%}\n  P={p:.2f}",
            (current_ytm * 100, p),
            fontsize=9,
        )

    # Show par line
    ax.axhline(y=bond.face, color="gray", linestyle=":", alpha=0.5)
    ax.text(
        ytm_range[1] * 100, bond.face + 0.5, "Par", fontsize=8, alpha=0.5
    )

    ax.set_xlabel("Yield to Maturity (%)")
    ax.set_ylabel("Price")
    ax.set_title(f"Price-Yield Relationship: {bond}")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig


def plot_key_rate_durations(
    bond: Bond,
    curve: YieldCurve,
    ax: Optional[plt.Axes] = None,
    **kwargs,
) -> plt.Figure:
    """
    Bar chart of key rate durations.

    Parameters
    ----------
    bond : Bond
        The bond to analyze.
    curve : YieldCurve
        Base yield curve.
    ax : matplotlib Axes, optional

    Returns
    -------
    matplotlib.Figure
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 5))
    else:
        fig = ax.get_figure()

    krd = key_rate_durations(bond, curve, **kwargs)
    mats = list(krd.keys())
    durations = list(krd.values())

    colors = ["#2196F3" if d >= 0 else "#f44336" for d in durations]
    ax.bar(range(len(mats)), durations, color=colors, edgecolor="white")
    ax.set_xticks(range(len(mats)))
    ax.set_xticklabels([f"{m}Y" for m in mats], rotation=45)

    ax.set_xlabel("Key Rate Maturity")
    ax.set_ylabel("Key Rate Duration")
    ax.set_title(f"Key Rate Durations: {bond}")
    ax.grid(True, alpha=0.3, axis="y")
    fig.tight_layout()
    return fig


def plot_curve_evolution(
    curves: Dict[str, YieldCurve],
    title: str = "Yield Curve Evolution",
    cmap: str = "viridis",
    ax: Optional[plt.Axes] = None,
) -> plt.Figure:
    """
    Plot yield curve evolution over time with color gradient.

    Parameters
    ----------
    curves : dict
        {date_label: YieldCurve} ordered chronologically.
    title : str
        Plot title.
    cmap : str
        Colormap name.
    ax : matplotlib Axes, optional

    Returns
    -------
    matplotlib.Figure
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    else:
        fig = ax.get_figure()

    n = len(curves)
    colormap = plt.cm.get_cmap(cmap, n)

    for i, (label, curve) in enumerate(curves.items()):
        t_dense = np.linspace(
            curve.maturities[0], curve.maturities[-1], 200
        )
        rates = curve.spot(t_dense) * 100
        ax.plot(
            t_dense, rates, color=colormap(i / max(n - 1, 1)),
            linewidth=1.2, alpha=0.8,
        )

    # Add colorbar
    sm = plt.cm.ScalarMappable(
        cmap=colormap,
        norm=plt.Normalize(vmin=0, vmax=n - 1),
    )
    labels = list(curves.keys())
    cbar = fig.colorbar(sm, ax=ax, ticks=[0, n - 1])
    cbar.ax.set_yticklabels([labels[0], labels[-1]])
    cbar.set_label("Date")

    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Rate (%)")
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return fig
