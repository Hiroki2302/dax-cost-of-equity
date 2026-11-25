"""Beta estimation."""

import pandas as pd


def estimate_beta(stock_excess: pd.Series, market_excess: pd.Series) -> dict[str, float]:
    """Estimate CAPM beta by OLS of stock on market excess returns.

    USER-WRITES (#3).

    Regression:
        (R_i - R_f)_t = alpha + beta * (R_m - R_f)_t + e_t

    OLS closed form (x = market excess, y = stock excess):
        beta      = Cov(x, y) / Var(x)
        alpha     = mean(y) - beta * mean(x)
        r_squared = Corr(x, y) ** 2

    Steps:
        1. Align both series on their common dates.
        2. Drop dates where either value is NaN.
        3. Estimate on the remaining observations.

    Args:
        stock_excess: Stock excess returns indexed by date (per period, decimal).
        market_excess: Market excess returns indexed by date, same frequency.

    Returns:
        Dict with keys:
            "alpha": intercept, per period (not annualized)
            "beta": slope
            "r_squared": coefficient of determination
            "n_obs": number of observations actually used (int)
    """
    raise NotImplementedError
