"""
Market data retrieval for US Treasury yield curve rates.

Primary source: US Treasury XML feed (no API key required).
Fallback source: FRED CSV endpoint.

Both sources provide daily constant-maturity Treasury (CMT) par rates.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, Tuple
from io import StringIO
import warnings
import xml.etree.ElementTree as ET

from .curve import YieldCurve, bootstrap_from_par_rates


# ── Column mappings ──────────────────────────────────────────────────────────

# Treasury XML field names → (display label, maturity in years)
_TREASURY_XML_FIELDS = {
    "BC_1MONTH": ("1M", 1 / 12),
    "BC_3MONTH": ("3M", 0.25),
    "BC_6MONTH": ("6M", 0.5),
    "BC_1YEAR": ("1Y", 1.0),
    "BC_2YEAR": ("2Y", 2.0),
    "BC_3YEAR": ("3Y", 3.0),
    "BC_5YEAR": ("5Y", 5.0),
    "BC_7YEAR": ("7Y", 7.0),
    "BC_10YEAR": ("10Y", 10.0),
    "BC_20YEAR": ("20Y", 20.0),
    "BC_30YEAR": ("30Y", 30.0),
}

# FRED series IDs → (display label, maturity in years)
_FRED_SERIES = {
    "DGS1MO": ("1M", 1 / 12),
    "DGS3MO": ("3M", 0.25),
    "DGS6MO": ("6M", 0.5),
    "DGS1": ("1Y", 1.0),
    "DGS2": ("2Y", 2.0),
    "DGS3": ("3Y", 3.0),
    "DGS5": ("5Y", 5.0),
    "DGS7": ("7Y", 7.0),
    "DGS10": ("10Y", 10.0),
    "DGS20": ("20Y", 20.0),
    "DGS30": ("30Y", 30.0),
}

# Tenor label → maturity in years (used throughout the module)
TENOR_MATURITIES = {
    "1M": 1 / 12,
    "3M": 0.25,
    "6M": 0.5,
    "1Y": 1.0,
    "2Y": 2.0,
    "3Y": 3.0,
    "5Y": 5.0,
    "7Y": 7.0,
    "10Y": 10.0,
    "20Y": 20.0,
    "30Y": 30.0,
}


# ── Treasury.gov XML feed ────────────────────────────────────────────────────

def _fetch_treasury_xml(year: int) -> pd.DataFrame:
    """
    Fetch Treasury par yield curve rates from the official XML feed.

    Parameters
    ----------
    year : int
        Calendar year to fetch (e.g., 2026).

    Returns
    -------
    pd.DataFrame
        Rates in decimal form with date index and tenor columns.
    """
    try:
        import requests
    except ImportError:
        raise ImportError("Install 'requests': pip install ratecurves[all]")

    url = (
        "https://home.treasury.gov/resource-center/data-chart-center/"
        "interest-rates/pages/xml"
        f"?data=daily_treasury_yield_curve&field_tdr_date_value={year}"
    )

    resp = requests.get(url, timeout=20)
    resp.raise_for_status()

    # Parse the Atom/XML feed
    root = ET.fromstring(resp.content)

    # Handle XML namespaces — try multiple known patterns
    # Treasury uses Atom + OData namespaces
    ns_variants = [
        {
            "atom": "http://www.w3.org/2005/Atom",
            "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
            "d": "http://schemas.microsoft.com/ado/2007/08/dataservices",
        },
    ]

    # Auto-detect namespaces from root tag
    root_tag = root.tag
    if "{" in root_tag:
        atom_ns = root_tag.split("}")[0].strip("{")
        ns_variants.insert(0, {
            "atom": atom_ns,
            "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
            "d": "http://schemas.microsoft.com/ado/2007/08/dataservices",
        })

    rows = []
    for ns in ns_variants:
        entries = root.findall("atom:entry", ns)
        if not entries:
            continue

        for entry in entries:
            content = entry.find("atom:content", ns)
            if content is None:
                continue
            props = content.find("m:properties", ns)
            if props is None:
                continue

            # Extract date
            date_el = props.find("d:NEW_DATE", ns)
            if date_el is None or date_el.text is None:
                continue

            date_str = date_el.text[:10]  # "2026-01-02T00:00:00"
            row = {"date": pd.Timestamp(date_str)}

            # Extract rates
            for xml_field, (label, _mat) in _TREASURY_XML_FIELDS.items():
                el = props.find(f"d:{xml_field}", ns)
                if el is not None and el.text is not None:
                    try:
                        row[label] = float(el.text) / 100.0
                    except ValueError:
                        pass

            if len(row) > 1:  # has at least one rate besides date
                rows.append(row)

        if rows:
            break  # found working namespace

    if not rows:
        raise RuntimeError(f"No data found in Treasury XML for year {year}.")

    df = pd.DataFrame(rows).set_index("date").sort_index()
    return df


# ── FRED CSV fallback ────────────────────────────────────────────────────────

def _fetch_fred_series(series_id: str, start: str, end: str) -> pd.Series:
    """Fetch a single FRED series via CSV (robust parsing)."""
    import requests

    url = (
        f"https://fred.stlouisfed.org/graph/fredgraph.csv"
        f"?id={series_id}&cosd={start}&coed={end}"
    )
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()

    # Parse CSV robustly — don't assume column names
    df = pd.read_csv(StringIO(resp.text))

    if df.shape[1] < 2:
        raise ValueError(f"Unexpected CSV format for {series_id}")

    # First column is date, second is value
    date_col = df.columns[0]
    val_col = df.columns[1]

    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    df = df.dropna(subset=[date_col])
    df = df.set_index(date_col)
    df.index.name = "date"
    return df[val_col]


def _fetch_fred_rates(start_date: str, end_date: str) -> pd.DataFrame:
    """Fetch Treasury CMT rates from FRED (fallback source)."""
    frames = {}
    for series_id, (label, _mat) in _FRED_SERIES.items():
        try:
            s = _fetch_fred_series(series_id, start_date, end_date)
            frames[label] = s / 100.0
        except Exception as e:
            warnings.warn(f"FRED: failed to fetch {label} ({series_id}): {e}")

    if not frames:
        raise RuntimeError("Could not fetch any data from FRED.")

    df = pd.concat(frames, axis=1)
    df.index.name = "date"
    return df.dropna(how="all")


# ── Public API ───────────────────────────────────────────────────────────────

def fetch_treasury_rates(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tenors: Optional[list] = None,
) -> pd.DataFrame:
    """
    Fetch US Treasury constant-maturity par rates.

    Tries Treasury.gov XML feed first; falls back to FRED if that fails.
    No API key required for either source.

    Parameters
    ----------
    start_date : str, optional
        'YYYY-MM-DD'. Default is 1 year ago.
    end_date : str, optional
        'YYYY-MM-DD'. Default is today.
    tenors : list, optional
        Specific tenors, e.g. ['3M', '2Y', '10Y']. Default is all.

    Returns
    -------
    pd.DataFrame
        Rates in decimal form (0.05 = 5%) with date index.

    Examples
    --------
    >>> from ratecurves.data import fetch_treasury_rates
    >>> df = fetch_treasury_rates(start_date='2025-01-01')
    >>> df.tail()
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y-%m-%d")
    if start_date is None:
        start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    years = list(range(start_year, end_year + 1))

    # ── Try Treasury.gov first ──
    try:
        frames = []
        for yr in years:
            try:
                frames.append(_fetch_treasury_xml(yr))
            except Exception:
                pass
        if frames:
            df = pd.concat(frames).sort_index()
            df = df.loc[start_date:end_date]
            if tenors:
                cols = [c for c in tenors if c in df.columns]
                df = df[cols]
            df = df.dropna(how="all")
            if not df.empty:
                return df
    except Exception:
        pass

    # ── Fallback: FRED ──
    warnings.warn("Treasury.gov unavailable, falling back to FRED.")
    df = _fetch_fred_rates(start_date, end_date)
    if tenors:
        cols = [c for c in tenors if c in df.columns]
        df = df[cols]
    return df


def get_latest_curve(
    method: str = "cubic",
    as_of: Optional[str] = None,
) -> Tuple[YieldCurve, pd.Series]:
    """
    Fetch the latest (or a specific date's) Treasury yield curve.

    Parameters
    ----------
    method : str
        Interpolation method for the curve.
    as_of : str, optional
        Specific date 'YYYY-MM-DD'. Default is most recent available.

    Returns
    -------
    tuple of (YieldCurve, pd.Series)
        The bootstrapped zero-coupon curve and the raw par rates.

    Examples
    --------
    >>> from ratecurves.data import get_latest_curve
    >>> curve, rates = get_latest_curve()
    >>> curve.spot(5)
    0.04...
    """
    end = as_of if as_of else datetime.now().strftime("%Y-%m-%d")
    start = (
        datetime.strptime(end, "%Y-%m-%d") - timedelta(days=60)
    ).strftime("%Y-%m-%d")

    df = fetch_treasury_rates(start_date=start, end_date=end)

    if as_of:
        idx = df.index.get_indexer([pd.Timestamp(as_of)], method="ffill")
        rates = df.iloc[idx[0]]
    else:
        rates = df.iloc[-1]

    rates = rates.dropna()

    maturities = []
    rate_values = []
    for tenor in rates.index:
        if tenor in TENOR_MATURITIES:
            maturities.append(TENOR_MATURITIES[tenor])
            rate_values.append(rates[tenor])

    if len(maturities) < 3:
        raise RuntimeError(
            f"Only {len(maturities)} tenors available — need at least 3."
        )

    curve = bootstrap_from_par_rates(
        np.array(maturities),
        np.array(rate_values),
        freq=2,
        method=method,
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
        'YYYY-MM-DD'.
    end_date : str, optional
        Default is today.
    freq : str
        Resampling frequency ('D', 'W', 'M', 'Q'). Default monthly.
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
            if tenor in TENOR_MATURITIES and not np.isnan(row[tenor]):
                maturities.append(TENOR_MATURITIES[tenor])
                rate_values.append(row[tenor])

        if len(maturities) >= 3:
            try:
                curve = bootstrap_from_par_rates(
                    np.array(maturities),
                    np.array(rate_values),
                    freq=2,
                    method=method,
                )
                curves[date.strftime("%Y-%m-%d")] = curve
            except (ValueError, RuntimeError):
                pass

    return curves