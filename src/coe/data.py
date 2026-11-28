"""Data access: configuration, downloads from open sources, local cache."""

import io
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import requests
import yaml
import yfinance as yf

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


# it drops the last row if its date is today or later
def drop_incomplete_last_row(
    prices: pd.DataFrame, today: pd.Timestamp | None = None
) -> pd.DataFrame:
    """Drop rows dated today or later, which yfinance may fill with intraday prices.

    Args:
        prices: Prices indexed by date (tz-naive).
        today: Reference date; defaults to today's date in Frankfurt.

    Returns:
        A new DataFrame containing only rows dated strictly before `today`.
    """
    if today is None:
        today = pd.Timestamp.now(tz="Europe/Berlin").normalize().tz_localize(None)
    return prices.loc[prices.index < today].copy()


# it downloads close prices
def download_prices(tickers: list[str], start: str, end: str) -> pd.DataFrame:
    """Download dividend- and split-adjusted daily closes from Yahoo Finance.

    Args:
        tickers: Yahoo Finance symbols.
        start: First date (inclusive), "YYYY-MM-DD".
        end: Last date (inclusive), "YYYY-MM-DD". yfinance treats `end` as
            exclusive, so one day is added before the request.

    Returns:
        DataFrame indexed by date ("date"), one column per ticker in the
        given order. Days without a price are NaN (not filled).

    Raises:
        ValueError: If any ticker returns no prices at all.
    """
    end_exclusive = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    raw = yf.download(tickers, start=start, end=end_exclusive, auto_adjust=True, progress=False)
    close = raw["Close"].reindex(columns=tickers)
    failed = [t for t in tickers if close[t].isna().all()]
    if failed:
        raise ValueError(f"No prices returned for: {', '.join(failed)}")
    close.index = pd.to_datetime(close.index).tz_localize(None)  # tokenize to naive datetime
    close.index.name = "date"  # originally it is Date but for consistency, date
    close.columns.name = None
    return drop_incomplete_last_row(close)


# it prepares a DataFrame: if cached, it loads from disk; otherwise fetches
def load_or_fetch(
    path: Path, fetch: Callable[[], pd.DataFrame], refresh: bool = False
) -> pd.DataFrame:
    """Return a cached table from `path`, or call `fetch` and cache its result.

    Args:
        path: CSV file of the cache (date index in the first column).
        fetch: Function without arguments that downloads the table.
        refresh: If True, ignore an existing cache and download again.

    Returns:
        The table as read back from the CSV, so a fresh download and a cache
        hit give identical objects.
    """
    if refresh or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)  # make a directory if it does not exist
        fetch().to_csv(path)  # execute the fetch and save as a CSV
        print(f"  downloaded -> {path}")
    else:
        print(f"  cache hit  -> {path}")
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


# it checks if a cached table covers the configured sample period, and warns if not
def check_coverage(table: pd.DataFrame, start: str, end: str, max_gap_days: int = 7) -> None:
    """Warn if a cached table does not span the configured sample period.

    A stale cache (e.g. after changing the dates in config.yaml) would
    otherwise be reused silently. Gaps of a few days at either end are
    normal (weekends, holidays, publication lags).
    """
    first, last = table.index.min(), table.index.max()
    gap = pd.Timedelta(days=max_gap_days)
    if first - pd.Timestamp(start) > gap or pd.Timestamp(end) - last > gap:
        print(
            f"  WARNING: cache covers {first.date()} to {last.date()}, "
            f"config asks for {start} to {end}; rerun with --refresh"
        )


# it downloads or loads all raw input data defined in config.yaml
def load_raw_data(config: dict, refresh: bool = False) -> dict[str, pd.DataFrame]:
    """Download (or load from cache) every raw input defined in config.yaml.

    Raw tables are stored as received, each on its own calendar; cleaning and
    alignment happen in a later step.

    Args:
        config: Parsed config.yaml.
        refresh: If True, download again even if a cache file exists.

    Returns:
        Dict with keys "stocks", "market" (adjusted closes, one column per
        ticker), "bund10y" and "estr" (one column, percent per annum).
    """
    raw_dir = ROOT / config["data"]["raw_dir"]
    start, end = config["dates"]["start"], config["dates"]["end"]
    stocks = list(config["stocks"]["tickers"])
    markets = [config["market"]["primary"], config["market"]["broad"]]
    bund, estr = config["risk_free"], config["risk_free_short"]

    sources = {
        "stocks": lambda: download_prices(stocks, start, end),
        "market": lambda: download_prices(markets, start, end),
        "bund10y": lambda: fetch_bundesbank(bund["url"], bund["series_id"], start).to_frame(
            "bund10y"
        ),
        "estr": lambda: fetch_ecb(estr["url"], estr["series_id"], start).to_frame("estr"),
    }
    raw = {}
    for name, fetch in sources.items():
        raw[name] = load_or_fetch(raw_dir / f"{name}.csv", fetch, refresh)
        check_coverage(raw[name], start, end)
    return raw
