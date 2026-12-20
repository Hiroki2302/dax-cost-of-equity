import numpy as np
import pandas as pd
import pytest

from coe.returns import (
    excess_returns,
    last_complete_period_end,
    period_end_dates,
    period_end_prices,
    period_risk_free,
)

# Two weeks around Easter 2024: Good Friday 2024-03-29 is a Xetra holiday.
CALENDAR = pd.DatetimeIndex(
    pd.to_datetime(
        [
            "2024-03-22",  # Fri
            "2024-03-25",
            "2024-03-26",
            "2024-03-27",
            "2024-03-28",  # Thu (Fri is Good Friday)
            "2024-04-02",  # Tue (Mon is Easter Monday)
            "2024-04-03",
            "2024-04-04",
            "2024-04-05",  # Fri
        ]
    ),
    name="date",
)


def test_weekly_period_end_uses_thursday_before_good_friday():
    ends = period_end_dates(CALENDAR, "weekly", "W-FRI")
    expected = pd.to_datetime(["2024-03-22", "2024-03-28", "2024-04-05"])
    assert list(ends) == list(expected)


def test_monthly_period_end_is_last_trading_day_of_month():
    ends = period_end_dates(CALENDAR, "monthly")
    assert list(ends) == list(pd.to_datetime(["2024-03-28", "2024-04-05"]))


def test_daily_period_ends_are_the_calendar():
    assert period_end_dates(CALENDAR, "daily").equals(CALENDAR)


def test_unknown_frequency_raises():
    with pytest.raises(ValueError):
        period_end_dates(CALENDAR, "quarterly")


def test_missing_period_end_price_stays_nan():
    # B has no close on Friday 2024-04-05: no fallback to Thursday's price.
    prices = pd.DataFrame({"A": np.arange(1.0, 10.0), "B": np.arange(1.0, 10.0)}, index=CALENDAR)
    prices.loc["2024-04-05", "B"] = np.nan
    weekly = period_end_prices(prices, "weekly", "W-FRI")
    assert weekly["A"].tolist() == [1.0, 5.0, 9.0]
    assert weekly["B"].iloc[:2].tolist() == [1.0, 5.0]
    assert np.isnan(weekly["B"].iloc[2])


def test_period_end_prices_does_not_modify_input():
    prices = pd.DataFrame({"A": np.arange(1.0, 10.0)}, index=CALENDAR)
    original = prices.copy()
    weekly = period_end_prices(prices, "weekly", "W-FRI")
    weekly.iloc[0, 0] = -1.0
    pd.testing.assert_frame_equal(prices, original)


def _rate() -> pd.Series:
    # Constant 3.6% p.a. -> 0.01% per calendar day (ACT/360).
    return pd.Series(3.6, index=CALENDAR, name="estr")


def test_period_risk_free_weekly_hand_example():
    ends = period_end_dates(CALENDAR, "weekly", "W-FRI")
    rf = period_risk_free(_rate(), ends, day_count_basis=360)
    # Week ending Thu 03-28: days 25 (3 cal. days since Fri), 26, 27, 28 (1 each)
    #   -> (1 + 0.0001*3) * (1.0001)^3 - 1
    week1 = (1 + 0.0003) * 1.0001**3 - 1
    # Week ending Fri 04-05: 02 (5 cal. days since Thu 03-28), 03, 04, 05
    week2 = (1 + 0.0005) * 1.0001**3 - 1
    assert list(rf.index) == list(ends[1:])
    assert rf.tolist() == pytest.approx([week1, week2])


def test_period_risk_free_daily_uses_previous_day_rate():
    rate = _rate()
    rate.loc["2024-03-25"] = 7.2  # rate dated Monday applies to Tuesday's return
    rf = period_risk_free(rate, CALENDAR, day_count_basis=360)
    assert rf.loc["2024-03-25"] == pytest.approx(0.0001 * 3)  # Friday's 3.6%
    assert rf.loc["2024-03-26"] == pytest.approx(0.0002)  # Monday's 7.2%


def test_period_risk_free_has_no_look_ahead():
    # Changing the rate on the last day of a period must not change that period.
    ends = period_end_dates(CALENDAR, "weekly", "W-FRI")
    base = period_risk_free(_rate(), ends)
    shocked_rate = _rate()
    shocked_rate.loc["2024-03-28"] = 50.0
    shocked = period_risk_free(shocked_rate, ends)
    assert shocked.loc["2024-03-28"] == pytest.approx(base.loc["2024-03-28"])
    assert shocked.loc["2024-04-05"] != pytest.approx(base.loc["2024-04-05"])


def test_period_risk_free_nan_if_any_day_missing():
    rate = _rate()
    rate.loc["2024-04-03"] = np.nan
    ends = period_end_dates(CALENDAR, "weekly", "W-FRI")
    rf = period_risk_free(rate, ends)
    assert not np.isnan(rf.loc["2024-03-28"])
    assert np.isnan(rf.loc["2024-04-05"])


def test_excess_returns_aligns_on_dates():
    dates = pd.to_datetime(["2024-01-05", "2024-01-12"])
    returns = pd.DataFrame({"A": [0.03, 0.01], "B": [0.02, -0.01]}, index=dates)
    rf = pd.Series([0.001], index=dates[:1])  # no rate for the second date
    result = excess_returns(returns, rf)
    assert result.loc[dates[0]].tolist() == pytest.approx([0.029, 0.019])
    assert result.loc[dates[1]].isna().all()


@pytest.mark.parametrize(
    ("frequency", "expected"),
    [
        ("daily", "2026-11-30"),
        ("weekly", "2026-11-27"),  # week of Mon 2026-11-30 ends Fri 2026-12-04
        ("monthly", "2026-11-30"),
    ],
)
def test_last_complete_period_end_on_a_monday_month_end(frequency, expected):
    calendar = pd.bdate_range("2026-10-01", "2026-11-30")
    ends = period_end_dates(calendar, frequency, "W-FRI")
    result = last_complete_period_end(ends, pd.Timestamp("2026-11-30"), frequency, "W-FRI")
    assert result == pd.Timestamp(expected)


def test_last_complete_period_end_mid_month_drops_partial_month():
    calendar = pd.bdate_range("2026-10-01", "2026-11-18")
    ends = period_end_dates(calendar, "monthly")
    result = last_complete_period_end(ends, pd.Timestamp("2026-11-18"), "monthly")
    assert result == pd.Timestamp("2026-10-30")


def test_last_complete_period_end_month_ending_on_weekend():
    # February 2026 ends on Saturday 28: Friday 27 completes the month.
    calendar = pd.bdate_range("2026-01-01", "2026-02-27")
    ends = period_end_dates(calendar, "monthly")
    result = last_complete_period_end(ends, pd.Timestamp("2026-02-27"), "monthly")
    assert result == pd.Timestamp("2026-02-27")
