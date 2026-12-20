"""Descriptive statistics of the price and return data."""

import numpy as np
import pandas as pd

from coe.returns import simple_returns


# return the drawdown of each series: the fall from its highest price so far.
def drawdowns(prices: pd.DataFrame) -> pd.DataFrame:
    """Compute the drawdown of each price series from its running maximum.

    Formula, per column and date t:
        drawdown_t = P_t / max(P_s for s <= t) - 1

    Uses only past prices (running maximum). NaN prices stay NaN.

    Returns:
        DataFrame of the same shape; 0 at a new high, negative below it.
    """
    return prices / prices.cummax() - 1


# summarize each price series with return, risk and distribution statistics.
def descriptive_stats(
    prices: pd.DataFrame, periods_per_year: int = 252, names: dict | None = None
) -> pd.DataFrame:
    """Summarize each series over the full sample, from its first valid price.

    Daily simple returns; days with a missing price give NaN returns that are
    skipped. Annualization: mean x periods_per_year (arithmetic) and
    std x sqrt(periods_per_year).

    Args:
        prices: Daily prices on the trading calendar, one column per series.
        periods_per_year: Trading days per year used to annualize.
        names: Optional ticker -> company name mapping.

    Returns:
        One row per series with: name, first_date, last_date, n_returns,
        total_return (last / first valid price - 1), ann_mean, ann_vol,
        skew, excess_kurtosis, min_return, max_return, max_drawdown.
    """
    returns = simple_returns(prices)
    first = prices.apply(lambda col: col.first_valid_index())
    last = prices.apply(lambda col: col.last_valid_index())
    first_price = pd.Series({c: prices.loc[first[c], c] for c in prices.columns})
    last_price = pd.Series({c: prices.loc[last[c], c] for c in prices.columns})
    stats = pd.DataFrame(
        {
            "name": pd.Series(names or {}).reindex(prices.columns),
            "first_date": first.dt.date,
            "last_date": last.dt.date,
            "n_returns": returns.count(),
            "total_return": last_price / first_price - 1,
            "ann_mean": returns.mean() * periods_per_year,
            "ann_vol": returns.std() * np.sqrt(periods_per_year),
            "skew": returns.skew(),
            "excess_kurtosis": returns.kurt(),
            "min_return": returns.min(),
            "max_return": returns.max(),
            "max_drawdown": drawdowns(prices).min(),
        }
    )
    stats.index.name = "series"
    return stats
