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
    
    aligned = pd.concat(
        [stock_excess, market_excess], axis=1, join="inner", keys=["stock", "market"]
    ).dropna()

    n_obs = len(aligned)

    x = aligned["market"]
    y = aligned["stock"]

    var_x = x.var()
    cov_xy = x.cov(y)

    beta = cov_xy / var_x
    alpha = y.mean() - beta * x.mean()
    r_squared = x.corr(y) ** 2

    return {
        "alpha": alpha,
        "beta": beta,
        "r_squared": r_squared,
        "n_obs": int(n_obs)
    }


# Blume (1971) adjustment to shrink beta towards 1.0.
def blume_adjust(beta: float, w_raw: float = 0.67, w_prior: float = 0.33) -> float:
    """Shrink a raw beta towards 1 (Blume 1971 adjustment).

    Formula:
        adjusted_beta = w_raw * raw_beta + w_prior * 1.0

    Works element-wise for a pandas Series; NaN stays NaN.
    """
    return w_raw * beta + w_prior * 1.0
