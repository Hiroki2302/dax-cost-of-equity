"""Cleaning: one trading calendar, explicit missing-value handling, quality summary."""

import pandas as pd


# it returns the trading days
def trading_calendar(market: pd.DataFrame, primary: str, start: str, end: str) -> pd.DatetimeIndex:
    """Return the trading days: dates in [start, end] with a price for the primary index.

    The DAX (^GDAXI) is computed on Xetra, so its dates define the Xetra
    trading calendar used for every processed table.
    """
    dates = market[primary].dropna().index
    return dates[(dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))]


# it puts stock and market prices on the trading calendar, without filling missing values
def clean_prices(
    stocks: pd.DataFrame, market: pd.DataFrame, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """Put stock and market prices on the trading calendar.

    Missing prices are NOT filled: a forward-filled price would create an
    artificial zero return and bias beta towards zero. They stay NaN and are
    dropped pairwise at estimation time.

    Args:
        stocks: Adjusted closes, one column per stock.
        market: Adjusted closes, one column per market proxy.
        calendar: Trading days to keep (see `trading_calendar`).

    Returns:
        DataFrame indexed by `calendar`, stock columns first, then market columns.
    """
    prices = pd.concat([stocks, market], axis=1, sort=True).reindex(calendar)
    prices.index.name = "date"
    return prices


# it puts risk-free rates on the trading calendar, with a limited forward fill
def clean_risk_free(
    rates: dict[str, pd.DataFrame], calendar: pd.DatetimeIndex, ffill_limit: int
) -> tuple[pd.DataFrame, pd.Series]:
    """Put risk-free rates on the trading calendar with a limited forward fill.

    A rate missing on a trading day (e.g. a TARGET2 holiday when Xetra is open)
    takes the last published value, for at most `ffill_limit` consecutive
    trading days. This uses only past information. Longer gaps stay NaN.

    Args:
        rates: One single-column DataFrame per rate (percent per annum).
        calendar: Trading days to keep.
        ffill_limit: Maximum number of consecutive trading days to fill.

    Returns:
        (rates on the calendar, number of filled values per column).
    """
    on_calendar = pd.concat([r.dropna() for r in rates.values()], axis=1, sort=True).reindex(
        calendar
    )
    filled = on_calendar.ffill(limit=ffill_limit)
    n_filled = (on_calendar.isna() & filled.notna()).sum()
    filled.index.name = "date"
    return filled, n_filled


# it summarizes the data availability per column of a processed table
def quality_summary(
    table: pd.DataFrame,
    kind: str,
    window_years: int,
    n_filled: pd.Series | None = None,
) -> pd.DataFrame:
    """Summarize data availability per column of a processed table.

    Args:
        table: Processed table on the trading calendar.
        kind: Label for all columns, e.g. "stock", "market", "risk_free".
        window_years: Longest estimation window; flags columns with less history.
        n_filled: Forward-filled values per column (risk-free rates only).

    Returns:
        One row per column with: kind, first_valid, last_valid, n_valid,
        missing (all NaN days), gaps (NaN days after the first valid value,
        i.e. not explained by a later listing), filled, years_available and
        full_window (True if data starts before the longest window does).
    """
    end = table.index.max()
    window_start = end - pd.DateOffset(years=window_years)  # it computes the data window
    first = table.apply(lambda col: col.first_valid_index())
    last = table.apply(lambda col: col.last_valid_index())
    after_first = table.apply(lambda col: col.loc[col.first_valid_index() :].isna().sum())
    summary = pd.DataFrame(
        {
            "kind": kind,
            "first_valid": first.dt.date,
            "last_valid": last.dt.date,
            "n_valid": table.notna().sum(),
            "missing": table.isna().sum(),
            "gaps": after_first,
            "filled": 0 if n_filled is None else n_filled,
            "years_available": ((last - first).dt.days / 365.25).round(2),
            "full_window": first <= window_start,
        }
    )
    summary.index.name = "series"
    return summary


# it builds the processed tables and the quality summary
def build_processed(
    config: dict, raw: dict[str, pd.DataFrame]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Turn raw tables into processed prices, risk-free rates and a quality summary.

    Args:
        config: Parsed config.yaml.
        raw: Output of `coe.data.load_raw_data`.

    Returns:
        (prices, risk_free, quality). Prices and risk-free rates share one
        trading calendar; quality has one row per series.
    """
    start, end = config["dates"]["start"], config["dates"]["end"]
    window = max(config["estimation"]["windows_years"])
    calendar = trading_calendar(raw["market"], config["market"]["primary"], start, end)

    prices = clean_prices(raw["stocks"], raw["market"], calendar)
    risk_free, n_filled = clean_risk_free(
        {"bund10y": raw["bund10y"], "estr": raw["estr"]}, calendar, config["ffill_limit_days"]
    )
    quality = pd.concat(
        [
            quality_summary(prices[raw["stocks"].columns], "stock", window),
            quality_summary(prices[raw["market"].columns], "market", window),
            quality_summary(risk_free, "risk_free", window, n_filled),
        ]
    )
    return prices, risk_free, quality
