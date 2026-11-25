import pandas as pd
import pytest

from coe.beta import estimate_beta

DATES = pd.to_datetime(["2024-01-05", "2024-01-12", "2024-01-19", "2024-01-26"])


# test the beta estimation function from the coe.beta module using the hand example
def test_estimate_beta_hand_example():
    # x - mean = [-1.5, -0.5, 0.5, 1.5]%, y - mean = [-0.5, -1.5, 1.5, 0.5]%
    # Cov ~ 3, Var(x) ~ 5, Var(y) ~ 5  ->  beta = 0.6, R^2 = 9/25 = 0.36
    # alpha = 0.025 - 0.6 * 0.025 = 0.01
    market = pd.Series([0.01, 0.02, 0.03, 0.04], index=DATES)
    stock = pd.Series([0.02, 0.01, 0.04, 0.03], index=DATES)
    result = estimate_beta(stock, market)
    assert result["beta"] == pytest.approx(0.6)
    assert result["alpha"] == pytest.approx(0.01)
    assert result["r_squared"] == pytest.approx(0.36)
    assert result["n_obs"] == 4


# test the beta estimation function from the coe.beta module 
# using a hand example with NaN values and extra dates
def test_estimate_beta_aligns_dates_and_drops_nan():
    # Exact line y = 0.001 + 2x on the 3 usable dates.
    market = pd.Series([0.01, -0.02, 0.03, 0.05], index=DATES)
    stock = pd.Series(
        [0.021, -0.039, float("nan"), 0.101, 0.5],  # NaN on 01-19; extra date at the end
        index=DATES.append(pd.DatetimeIndex(["2024-02-02"])),
    )
    result = estimate_beta(stock, market)
    assert result["n_obs"] == 3
    assert result["beta"] == pytest.approx(2.0)
    assert result["alpha"] == pytest.approx(0.001)
    assert result["r_squared"] == pytest.approx(1.0)
