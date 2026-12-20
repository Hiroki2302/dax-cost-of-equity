"""Return calculations: simple returns, period-end resampling, risk-free per period."""

import numpy as np
import pandas as pd

# Pandas period codes per return frequency; weekly uses config `weekly_anchor`.
DAILY_PERIOD = "D"
MONTHLY_PERIOD = "M"


# Return frequency codes for pandas period resampling.
def period_code(frequency: str, weekly_anchor: str = "W-FRI") -> str:
    """Return the pandas period code of a return frequency.

    Raises:
        ValueError: If `frequency` is not "daily", "weekly" or "monthly".
    """
    codes = {"daily": DAILY_PERIOD, "weekly": weekly_anchor, "monthly": MONTHLY_PERIOD}
    if frequency not in codes:
        raise ValueError(f"Unknown frequency: {frequency!r}")
    return codes[frequency]


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Compute simple (arithmetic) returns from a price table.

    USER-WRITES (#3).

    Formula, per column and date t:
        r_t = P_t / P_{t-1} - 1

    Args:
        prices: Prices indexed by date (sorted ascending), one column per
            ticker. May contain NaN for missing prices.

    Returns:
        DataFrame with the same columns. The first date is dropped (no
        previous price). Other NaNs are NOT filled: a return is NaN if either
        P_t or P_{t-1} is missing. The input DataFrame must not be modified.
    """

    returns = prices.div(prices.shift(1)) - 1  # compute simple returns
    returns = returns.iloc[1:]  # drop the first row (no previous price)

    return returns


# return the last trading day.
def period_end_dates(
    calendar: pd.DatetimeIndex, frequency: str, weekly_anchor: str = "W-FRI"
) -> pd.DatetimeIndex:
    """Return the last trading day of each period on the trading calendar.

    Weekly periods end on `weekly_anchor` (e.g. "W-FRI": Saturday to Friday);
    if that weekday is a holiday (e.g. Good Friday), the period ends on the
    last trading day before it. The same dates apply to every series, so stock
    and market returns always cover the same days.

    Args:
        calendar: Trading days, sorted ascending.
        frequency: "daily", "weekly" or "monthly".
        weekly_anchor: Pandas weekly period code for weekly returns.

    Returns:
        Period-end trading days, sorted ascending. For "daily", the calendar.
    """
    if frequency == "daily":
        return calendar
    periods = calendar.to_period(period_code(frequency, weekly_anchor))
    last_days = calendar.to_series().groupby(periods).max()
    return pd.DatetimeIndex(last_days.to_numpy(), name=calendar.name)


# return the last price of each period.
def period_end_prices(
    prices: pd.DataFrame, frequency: str, weekly_anchor: str = "W-FRI"
) -> pd.DataFrame:
    """Select each period's closing prices: the close on its last trading day.

    Missing prices are NOT replaced by an earlier price in the period: a
    series without a close on the period-end day gets NaN, so its returns
    for that period and the next are NaN (no mismatched return intervals).

    Args:
        prices: Prices on the trading calendar (index = trading days).
        frequency: "daily", "weekly" or "monthly".
        weekly_anchor: Pandas weekly period code for weekly returns.

    Returns:
        New DataFrame indexed by period-end trading days.
    """
    ends = period_end_dates(prices.index, frequency, weekly_anchor)
    return prices.loc[ends].copy()


# return the last period end on or before the end date whose period is complete.
def last_complete_period_end(
    period_ends: pd.DatetimeIndex, end: pd.Timestamp, frequency: str, weekly_anchor: str = "W-FRI"
) -> pd.Timestamp:
    """Return the last period-end date on or before `end` whose period is complete.

    A period is complete if `end` is on or after its last business day
    (Mon-Fri). Example: with end = Monday 2026-11-30, the monthly period
    November 2026 is complete, but the week ending Friday 2026-12-04 is not,
    so weekly returns end on Friday 2026-11-27.

    Limitation: exchange holidays are not known beyond `end`. If `end` is the
    last trading day of a period that ends on a holiday (e.g. 30 Dec before a
    closed 31 Dec), that period counts as incomplete.

    Args:
        period_ends: Period-end trading days (see `period_end_dates`).
        end: Sample end date.
        frequency: "daily", "weekly" or "monthly".
        weekly_anchor: Pandas weekly period code.

    Returns:
        The window end date for this frequency.
    """
    code = period_code(frequency, weekly_anchor)
    candidates = period_ends[period_ends <= end]
    nominal_end = candidates.to_period(code).end_time.normalize()
    # Roll a Saturday (weekday 5) or Sunday (6) period end back to Friday (4).
    weekend_days = np.maximum(nominal_end.day_of_week - 4, 0)
    last_business_day = nominal_end - pd.to_timedelta(weekend_days, unit="D")
    complete = candidates[last_business_day <= end]
    if len(complete) == 0:
        raise ValueError(f"No complete {frequency} period on or before {end.date()}")
    return complete[-1]


# return the risk-free return for each period, compounded from daily overnight rates.
def period_risk_free(
    rate: pd.Series, period_ends: pd.DatetimeIndex, day_count_basis: int = 360
) -> pd.Series:
    """Convert a daily overnight rate (% p.a.) into risk-free returns per period.

    Rolled overnight deposit, ACT/`day_count_basis`:
        r_period = prod_d (1 + rate_{d-1} / 100 * days_d / basis) - 1
    over the trading days d in (previous period end, period end], where
    days_d = calendar days since the previous trading day and rate_{d-1} is
    the rate dated the previous trading day (published before d's close,
    so no look-ahead). These are exactly the days a period's price return
    spans, so both are labelled with the same period-end date.

    Args:
        rate: Overnight rate in percent per annum, indexed by trading day.
        period_ends: Period-end trading days (see `period_end_dates`), a
            subset of `rate.index`.
        day_count_basis: Days per year of the money-market convention.

    Returns:
        Series indexed by `period_ends[1:]` (the first period has no start).
        NaN if any daily factor in the period is NaN.
    """
    days = rate.index.to_series().diff().dt.days
    factor = 1 + rate.shift(1) / 100 * days / day_count_basis
    # Label each day with the first period end on or after it.
    position = np.searchsorted(period_ends, rate.index, side="left")
    inside = (position > 0) & (position < len(period_ends))
    labels = period_ends[position[inside]]
    factor = factor[inside]
    compounded = factor.groupby(labels).prod() - 1
    has_nan = factor.isna().groupby(labels).any()
    compounded[has_nan] = np.nan
    compounded.index.name = rate.index.name
    return compounded.reindex(period_ends[1:]).rename(rate.name)


# return the excess returns of each column over the risk-free return of the same period.
def excess_returns(returns: pd.DataFrame, rf: pd.Series) -> pd.DataFrame:
    """Subtract the risk-free return of the same period from every column.

    Dates are aligned explicitly: a return date without a risk-free value
    gives NaN rather than a silently mismatched rate.
    """
    return returns.sub(rf.reindex(returns.index), axis=0)
