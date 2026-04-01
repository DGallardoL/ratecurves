"""
Market data retrieval from FRED (Federal Reserve Economic Data).

Fetches US Treasury yield curve data directly from the FRED API
(no API key required for the public XML endpoint).
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple
from io import StringIO
import warnings

from .curve import YieldCurve, bootstrap_from_par_rates


# FRED series IDs for US Treasury Constant Maturity Rates
TREASURY_SERIES = {
    "1M": ("DGS1MO", 1 / 12),
    "3M": ("DGS3MO", 0.25),
    "6M": ("DGS6MO", 0.5),
    "1Y": ("DGS1", 1.0),
    "2Y": ("DGS2", 2.0),
    "3Y": ("DGS3", 3.0),
    "5Y": ("DGS5", 5.0),
    "7Y": ("DGS7", 7.0),
    "10Y": ("DGS10", 10.0),
    "20Y": ("DGS20", 20.0),
    "30Y": ("DGS30", 30.0),
}


def fetch_treasury_rates(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tenors: Optional[list] = None,
) -> pd.DataFrame:
    """
    Fetch US Treasury constant maturity rates from FRED.

    Uses the public FRED CSV endpoint (no API key required).

    Parameters
    ----------
    start_date : str, optional
        Start date as 'YYYY-MM-DD'. Default is 1 year ago.
    end_date : str, optional
        End date as 'YYYY-MM-DD'. Default is today.
    tenors : list, optional
        Specific tenors to fetch (e.g., ['3M', '2Y', '10Y']).
        Default is all available tenors.

    Returns
    -------
    pd.DataFrame
        DataFrame with dates as index and tenor columns.
        Rates are in decimal form (e.g., 0.05 for 5%).

    Examples
    --------
    >>> from ratecurves.data import fetch_treasury_rates
    >>> df = fetch_treasury_rates(start_date='2024-01-01')
    >>> df.tail()
    """
    try:
        import requests
    except ImportError:
        raise ImportError(
            "The 'requests' package is required for data fetching. "
            "Install it with: pip install requests"
        )

    if end_date is None:
        end_date = datetime.now().strftime("%Y-%m-%d")
    if start_date is None:
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

    if tenors is None:
        series_to_fetch = TREASURY_SERIES
    else:
        series_to_fetch = {k: v for k, v in TREASURY_SERIES.items() if k in tenors}

    frames = {}
    for tenor, (series_id, _mat) in series_to_fetch.items():
        url = (
            f"https://fred.stlouisfed.org/graph/fredgraph.csv"
            f"?id={series_id}"
            f"&cosd={start_date}"
            f"&coed={end_date}"
        )
        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
            df = pd.read_csv(StringIO(resp.text), parse_dates=["DATE"])
            df = df.set_index("DATE")
            col = df.columns[0]
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df = df.rename(columns={col: tenor})
            # Convert from percentage to decimal
            df[tenor] = df[tenor] / 100.0
            frames[tenor] = df[tenor]
        except Exception as e:
            warnings.warn(f"Failed to fetch {tenor} ({series_id}): {e}")

    if not frames:
        raise RuntimeError(
            "Could not fetch any Treasury data from FRED. "
            "Check your internet connection."
        )

    result = pd.concat(frames.values(), axis=1)
    result = result.dropna(how="all")
    result.index.name = "date"
    return result


def get_latest_curve(
    method: str = "cubic",
    as_of: Optional[str] = None,
) -> Tuple[YieldCurve, pd.Series]:
    """
    Fetch the latest (or a specific date's) Treasury yield curve
    and return a YieldCurve object.

    Parameters
    ----------
    method : str
        Interpolation method for the curve.
    as_of : str, optional
        Specific date 'YYYY-MM-DD'. Default is the most recent available.

    Returns
    -------
    tuple of (YieldCurve, pd.Series)
        The constructed yield curve and the raw rate data.

    Examples
    --------
    >>> from ratecurves.data import get_latest_curve
    >>> curve, rates = get_latest_curve()
    >>> print(curve)
    YieldCurve(...)
    >>> curve.spot(5)
    0.04...
    """
    end = as_of if as_of else datetime.now().strftime("%Y-%m-%d")
    start = (
        datetime.strptime(end, "%Y-%m-%d") - timedelta(days=30)
    ).strftime("%Y-%m-%d")

    df = fetch_treasury_rates(start_date=start, end_date=end)

    if as_of:
        # Find the closest date
        idx = df.index.get_indexer([pd.Timestamp(as_of)], method="ffill")
        rates = df.iloc[idx[0]]
    else:
        rates = df.iloc[-1]

    rates = rates.dropna()

    maturities = []
    rate_values = []
    for tenor in rates.index:
        if tenor in TREASURY_SERIES:
            _, mat = TREASURY_SERIES[tenor]
            maturities.append(mat)
            rate_values.append(rates[tenor])

    maturities = np.array(maturities)
    rate_values = np.array(rate_values)

    # Treasury CMT rates are par rates; bootstrap to get zero rates
    curve = bootstrap_from_par_rates(
        maturities, rate_values, freq=2, method=method
    )

    return curve, rates


def fetch_historical_curves(
    start_date: str,
    end_date: Optional[str] = None,
    freq: str = "M",
    method: str = "cubic",
) -> Dict[str, YieldCurve]:
    """
    Fetch historical yield curves at a given frequency.

    Parameters
    ----------
    start_date : str
        Start date 'YYYY-MM-DD'.
    end_date : str, optional
        End date. Default is today.
    freq : str
        Resampling frequency ('D', 'W', 'M', 'Q'). Default is monthly.
    method : str
        Interpolation method.

    Returns
    -------
    dict
        {date_string: YieldCurve} for each sampled date.
    """
    df = fetch_treasury_rates(start_date=start_date, end_date=end_date)
    df = df.dropna()

    if freq != "D":
        df = df.resample(freq).last().dropna()

    curves = {}
    for date, row in df.iterrows():
        maturities = []
        rate_values = []
        for tenor in row.index:
            if tenor in TREASURY_SERIES and not np.isnan(row[tenor]):
                _, mat = TREASURY_SERIES[tenor]
                maturities.append(mat)
                rate_values.append(row[tenor])

        if len(maturities) >= 3:
            try:
                curve = bootstrap_from_par_rates(
                    maturities, rate_values, freq=2, method=method
                )
                curves[date.strftime("%Y-%m-%d")] = curve
            except (ValueError, RuntimeError):
                pass

    return curves
