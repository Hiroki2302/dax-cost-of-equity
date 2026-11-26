"""Data access: configuration, downloads from open sources, local cache."""

import io
from pathlib import Path

import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]


# load the project configuration from config.yaml
def load_config(path: Path = ROOT / "config.yaml") -> dict:
    """Read the project configuration."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


# it parses a Bundesbank time-series CSV into a float Series indexed by date
def parse_bundesbank_csv(text: str, name: str) -> pd.Series:
    """Parse a Bundesbank time-series CSV into a float Series indexed by date.

    The CSV starts with metadata rows; data rows are those whose first column
    parses as a date. Missing values (weekends, holidays) are coded as "." and
    become NaN.

    Args:
        text: CSV content, already decoded (BOM removed).
        name: Name given to the returned Series (e.g. the series ID).

    Returns:
        Float Series indexed by date; NaN where the source has no value.
    """
    raw = pd.read_csv(io.StringIO(text), header=None, usecols=[0, 1], names=["date", "value"])
    raw["date"] = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
    data = raw.dropna(subset=["date"]).set_index("date")["value"]
    return pd.to_numeric(data, errors="coerce").rename(name)


# it fetches a time series from Bundesbank and returns it as a float time series
def fetch_bundesbank(base_url: str, series_id: str, start: str) -> pd.Series:
    """Fetch a Bundesbank time series (CSV) as a float Series indexed by date.

    The request times out after 30 s and raises on an unsuccessful response.
    The body is decoded with "utf-8-sig" to strip the byte-order mark, then
    parsed by `parse_bundesbank_csv`.
    """
    url = base_url + series_id
    params = {"startPeriod": start, "format": "csv", "lang": "en"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    return parse_bundesbank_csv(text, series_id)

# it parses an ECB Data Portal "csvdata" response into a float Series
def parse_ecb_csv(text: str, name: str) -> pd.Series:
    """Parse an ECB Data Portal "csvdata" response into a float Series.

    Args:
        text: CSV content with columns TIME_PERIOD and OBS_VALUE (among others).
        name: Name given to the returned Series (e.g. the series ID).

    Returns:
        Float Series indexed by period start date, sorted ascending.
    """
    df = pd.read_csv(io.StringIO(text), usecols=["TIME_PERIOD", "OBS_VALUE"])
    df["TIME_PERIOD"] = pd.to_datetime(df["TIME_PERIOD"])
    series = df.set_index("TIME_PERIOD")["OBS_VALUE"].sort_index()
    series.index.name = "date"
    return pd.to_numeric(series, errors="coerce").rename(name)


# fetch a time series data from the ECB Data Portal
def fetch_ecb(base_url: str, series_id: str, start: str) -> pd.Series:
    """Fetch an ECB Data Portal series as a float Series indexed by period.

    Same structure as `fetch_bundesbank`; parsing is done by `parse_ecb_csv`.
    """
    url = base_url + series_id
    params = {"startPeriod": start, "format": "csvdata"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    return parse_ecb_csv(response.text, series_id)
