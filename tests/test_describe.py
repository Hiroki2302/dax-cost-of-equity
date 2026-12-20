import numpy as np
import pandas as pd
import pytest

from coe.describe import descriptive_stats, drawdowns

DATES = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])


def test_drawdowns_hand_example():
    prices = pd.DataFrame({"A": [100.0, 120.0, 90.0, 130.0]}, index=DATES)
    # running max 100, 120, 120, 130 -> 0, 0, 90/120 - 1 = -0.25, 0
    assert drawdowns(prices)["A"].tolist() == pytest.approx([0.0, 0.0, -0.25, 0.0])


def test_descriptive_stats_hand_example():
    prices = pd.DataFrame(
        {"A": [100.0, 110.0, 99.0, 108.9], "B": [np.nan, 50.0, 55.0, 55.0]}, index=DATES
    )
    stats = descriptive_stats(prices, periods_per_year=252, names={"A": "Alpha"})
    a = stats.loc["A"]
    # returns A: +10%, -10%, +10% -> mean 0.1/3, total 108.9/100 - 1
    assert a["name"] == "Alpha"
    assert a["n_returns"] == 3
    assert a["total_return"] == pytest.approx(0.089)
    assert a["ann_mean"] == pytest.approx(0.1 / 3 * 252)
    assert a["ann_vol"] == pytest.approx(pd.Series([0.1, -0.1, 0.1]).std() * np.sqrt(252))
    assert a["max_drawdown"] == pytest.approx(-0.10)
    # B starts later: first valid price 50 on 2024-01-03, 2 returns
    b = stats.loc["B"]
    assert b["first_date"] == pd.Timestamp("2024-01-03").date()
    assert b["n_returns"] == 2
    assert b["total_return"] == pytest.approx(0.10)
