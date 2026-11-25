import pandas as pd
import pytest

from coe.returns import simple_returns


# it is a helper function to generate a small example DataFrame for function testings
def _prices() -> pd.DataFrame:
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    return pd.DataFrame({"A": [100.0, 110.0, 99.0], "B": [50.0, 50.0, 55.0]}, index=dates)


# test the simple returns functions from the coe.returns module
# the expected stores the expected returns calculated by hand
# result stores the returns by simple_returns
# then it checks if the two are identical
def test_simple_returns_hand_example():
    # A: 110/100 - 1 = 0.10, 99/110 - 1 = -0.10
    # B: 50/50 - 1 = 0.00,   55/50 - 1 = 0.10
    expected = pd.DataFrame(
        {"A": [0.10, -0.10], "B": [0.00, 0.10]},
        index=pd.to_datetime(["2024-01-03", "2024-01-04"]),
    )
    result = simple_returns(_prices())
    pd.testing.assert_frame_equal(result, expected, check_freq=False)


# test if the simple returns function keeps missing values as NaN in the output
# the nan is inserted to the DataFrame and then the function is called
# there are two checks, one for the column with NaN and one for the column without NaN
def test_simple_returns_keeps_missing_as_nan():
    prices = _prices()
    prices.loc["2024-01-03", "A"] = float("nan")
    result = simple_returns(prices)
    # Both A returns touch the missing price -> NaN; B is unaffected.
    assert result["A"].isna().all()
    assert result["B"].tolist() == pytest.approx([0.0, 0.10])


# test if the simple returns function does not modify the input DataFrame
# first a copy of the input dataframe is made, the nfunctions is called
# then the original and copied DataFrames are compared to chekc if they are identical
def test_simple_returns_does_not_modify_input():
    prices = _prices()
    original = prices.copy()
    simple_returns(prices)
    pd.testing.assert_frame_equal(prices, original)
