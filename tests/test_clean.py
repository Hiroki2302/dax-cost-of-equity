import math

import pandas as pd

from coe.clean import clean_prices, clean_risk_free, quality_summary, trading_calendar


# it is a helper function to generate a df of dates and values
def _frame(values: dict, dates: list[str]) -> pd.DataFrame:
    df = pd.DataFrame(values, index=pd.to_datetime(dates))
    df.index.name = "date"
    return df


# it tests if trading_calendar returns the primary index dates within the sample range
def test_trading_calendar_uses_primary_index_dates_within_sample():
    market = _frame(
        {"^GDAXI": [1.0, float("nan"), 3.0, 4.0]},
        ["2026-10-28", "2026-10-29", "2026-10-30", "2026-11-02"],
    )
    calendar = trading_calendar(market, "^GDAXI", "2026-10-01", "2026-10-30")
    # 10-29 has no index value, 11-02 is after the sample end
    assert list(calendar) == list(pd.to_datetime(["2026-10-28", "2026-10-30"]))


# it tests if clean_prices reindexes properly
def test_clean_prices_reindexes_without_filling():
    stocks = _frame({"A": [10.0, 11.0]}, ["2026-10-28", "2026-10-30"])
    market = _frame({"M": [100.0, 101.0, 102.0]}, ["2026-10-28", "2026-10-29", "2026-10-30"])
    calendar = pd.to_datetime(["2026-10-28", "2026-10-29", "2026-10-30"])
    prices = clean_prices(stocks, market, calendar)
    assert list(prices.columns) == ["A", "M"]
    assert math.isnan(prices.loc["2026-10-29", "A"])  # missing price stays NaN


# it tests if clean_risk_free fills at most ffill_limit days
def test_clean_risk_free_fills_at_most_limit_days():
    calendar = pd.bdate_range("2026-10-01", periods=8)
    # Published on day 1 only, then a gap of 7 trading days
    rate = _frame({"r": [2.0]}, ["2026-10-01"])
    filled, n_filled = clean_risk_free({"r": rate}, calendar, ffill_limit=5)
    assert filled["r"].iloc[:6].tolist() == [2.0] * 6  # day 1 + 5 filled days
    assert filled["r"].iloc[6:].isna().all()  # beyond the limit stays NaN
    assert n_filled["r"] == 5


# it tests if quality_summary counts missing values and gaps correctly
def test_quality_summary_separates_late_listing_from_gaps():
    table = _frame(
        {"early": [1.0, 2.0, float("nan"), 4.0], "late": [float("nan"), float("nan"), 3.0, 4.0]},
        ["2020-01-02", "2022-01-03", "2025-01-02", "2026-01-02"],
    )
    summary = quality_summary(table, "stock", window_years=5)
    assert summary.loc["early", "missing"] == 1
    assert summary.loc["early", "gaps"] == 1  # NaN after the first price: a real gap
    assert summary.loc["late", "missing"] == 2
    assert summary.loc["late", "gaps"] == 0  # NaN only before the first price
    assert bool(summary.loc["early", "full_window"]) is True  # starts before 2021-01-02
    assert bool(summary.loc["late", "full_window"]) is False
