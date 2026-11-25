"""Check that the free data sources used in Week 1 are reachable and sensible.

Prints, for each source: date range, number of rows and missing values.
Nothing is saved; this is a diagnostic script (Issue #1).

Usage:
    uv run python scripts/check_sources.py
"""

import io
import sys
from pathlib import Path

import pandas as pd
import requests
import yaml
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]

# Broad-index candidates compared in Issue #1. The chosen one (EXSA.DE) is in
# config.yaml; ^STOXX is kept here to show why it was rejected (price index).
BROAD_INDEX_CANDIDATES = {
    "^STOXX": "STOXX Europe 600 (price index)",
    "EXSA.DE": "iShares STOXX Europe 600 UCITS ETF (DE), distributing",
}


# load the project configuration from config.yaml
def load_config(path: Path = ROOT / "config.yaml") -> dict:
    """Read the project configuration."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


# download adjusted close price from Yahoo Finance for given ticker and period, the default is 1y
# if the download fails, it returns an empty Series by if df.empty
# if the download is successful, it returns a Series of adjusted close prices with the ticker as the name
def download_adjusted_close(ticker: str, period: str = "1y") -> pd.Series:
    """Download dividend- and split-adjusted daily closes from Yahoo Finance."""
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    if df.empty:
        return pd.Series(dtype=float, name=ticker)
    close = df["Close"]
    if isinstance(close, pd.DataFrame):  # yfinance returns MultiIndex columns
        close = close[ticker]
    return close.rename(ticker)


# It summarizes a given series: the date range, the num of rows, and missing values
# if the series is empty, it prints a fail message and returns False
def summarize(series: pd.Series, label: str) -> bool:
    """Print date range, row count and missing values; return True if usable."""
    if series.empty:
        print(f"  [FAIL] {label}: no data returned")
        return False
    print(
        f"  [OK]   {label}: {series.index.min().date()} to {series.index.max().date()}, "
        f"rows={len(series)}, missing={int(series.isna().sum())}"
    )
    return True


# it fetches a time series from Bundesbank and returns it as a float time series
# the CSV start with metadata rows which are date and value
# url and params: set the url to reach and the params specify how to fetch the data
# response will be timedout after 30 sec, and it raises an error if the response is not successful
# text = ...: decode the response as a bite string and read it as a CSV file, -sig is used to remove the BOM if present
# raw = ...: read the CSV file and use only the first two columns, which are date and value
# io.StringIO(text) is used to convert the string to a file-like object so that pandas can read it as a CSV
# row["date"] = ...: convert the date column to datetime format, and if it fails, it will be set to NaT:
# the first row would be the "." since it is not a date
# drop the rows with NaT
# return the value column as a float series, and the empty "." will be converted to NaN (erros="coerce")
# return has a name of the series_id, which is the name of the series in the config.yaml
def fetch_bundesbank(base_url: str, series_id: str, start: str) -> pd.Series:
    """Fetch a Bundesbank time series (CSV) as a float Series indexed by date.

    The CSV starts with metadata rows; data rows are those whose first column
    parses as a date. Missing values (weekends, holidays) are coded as ".".
    """
    url = base_url + series_id
    params = {"startPeriod": start, "format": "csv", "lang": "en"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    text = response.content.decode("utf-8-sig")
    raw = pd.read_csv(io.StringIO(text), header=None, usecols=[0, 1], names=["date", "value"])
    raw["date"] = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
    data = raw.dropna(subset=["date"]).set_index("date")["value"]
    return pd.to_numeric(data, errors="coerce").rename(series_id)


# fetch a time series data from the ECB Data Portal
# The structure of the function is similar to fetch_bundesbank
def fetch_ecb(base_url: str, series_id: str, start: str) -> pd.Series:
    """Fetch an ECB Data Portal series as a float Series indexed by period."""
    url = base_url + series_id
    params = {"startPeriod": start, "format": "csvdata"}
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    df = pd.read_csv(io.StringIO(response.text), usecols=["TIME_PERIOD", "OBS_VALUE"])
    df["TIME_PERIOD"] = pd.to_datetime(df["TIME_PERIOD"])
    return df.set_index("TIME_PERIOD")["OBS_VALUE"].rename(series_id)


# it checks the prices 
# arguments:
#   list of tickers: e.g. ["^GDAXI", "SAP.DE", "SIE.DE"]
#   heading: a string to print before the summary: e.g. "===== DAX and constituents, adj close, ~1y ====="
#   names: a dictionary of ticker to name mapping, e.g. {"^GDAXI": "DAX", "SAP.DE": "SAP SE"}, can be skipped (=none)
# it returns True if all tickers are successfully downloaded and summarized, False otherwise
# print the heading, and then let ok = True which indicates all tickers are successfully downloaded and summarized
# for each ticker, make a label if names is provided, and download the adj price
# It download is successful, it summarize the series, otherwise it prints FAIL and ok = False
def check_prices(tickers: list[str], heading: str, names: dict[str, str] | None = None) -> bool:
    """Download and summarize ~1 year of adjusted closes for each ticker."""
    print(heading)
    ok = True
    for ticker in tickers:
        label = f"{ticker} ({names[ticker]})" if names else ticker
        try:
            ok &= summarize(download_adjusted_close(ticker), label)
        except Exception as exc:  # report any source failure, never hide it
            print(f"  [FAIL] {label}: {exc}")
            ok = False
    return ok


# It checks if the yield series described by a config entry is fetchable and sensible
# it recieves the fetch function, the source dictionary, start date and the heading
# the following process is similar to check_prices: print the heading, try to fetch the series, if it fails print FAIL and return False
# if the fetch is successful, summarize the series, if it fails print FAIL and return False
def check_rate(fetch, source: dict, start: str, heading: str) -> bool:
    """Fetch a yield series described by a config entry; print summary and last rows."""
    print(heading)
    series_id = source["series_id"]
    try:
        series = fetch(source["url"], series_id, start)
    except Exception as exc:
        print(f"  [FAIL] {series_id}: {exc}")
        return False
    ok = summarize(series, series_id)
    if ok:
        print("  Last 5 non-missing rows (percent p.a.):")
        for date, value in series.dropna().tail(5).items():
            print(f"    {date.date()}  {value:.2f}")
    return ok


# it is the main function to run all source checks and return a non-zero exit code if any fails
# load the config and set rf, date
# use 4 data sources to check if functions works
# check_prices or rates also get a fetch function and call it in the function
# it returns 0 if all checks are successful, otherwise it returns 1
def main() -> int:
    """Run all source checks; return a non-zero exit code if any fails."""
    config = load_config()
    rf = config["risk_free"]
    one_year_ago = (pd.Timestamp.today() - pd.DateOffset(years=1)).strftime("%Y-%m-%d")

    results = {
        "DAX + stocks (yfinance)": check_prices(
            [config["market"]["primary"], *config["stocks"]["tickers"]],
            "\n1) DAX and constituents, adjusted close, ~1 year (yfinance)",
        ),
        "Broad European index (yfinance)": check_prices(
            list(BROAD_INDEX_CANDIDATES),
            "\n2) Broad European index candidates, ~1 year (yfinance)",
            BROAD_INDEX_CANDIDATES,
        ),
        "10y Bund daily (Bundesbank)": check_rate(
            fetch_bundesbank,
            rf,
            one_year_ago,
            "\n3) 10y German Bund yield, daily (Bundesbank, Svensson zero-coupon)",
        ),
        "10y Bund monthly (ECB, fallback)": check_rate(
            fetch_ecb,
            rf["fallback"],
            one_year_ago[:7],
            "\n4) 10y German government bond yield, monthly (ECB IRS, fallback)",
        ),
    }

    print("\nSummary")
    for name, ok in results.items():
        print(f"  {'OK  ' if ok else 'FAIL'} {name}")
    return 0 if all(results.values()) else 1


# if the script is run directly, it calls the main function and exits with the return code
# as we saw, it returns 0 if all checks are successful, otherwise it returns 1
# when error occurs, it prints the error message and returns 1 and stops the workflow
if __name__ == "__main__":
    sys.exit(main())
