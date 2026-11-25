import pandas as pd
import pytest

from coe.capm import cost_of_equity

# test the cost of equity function from the coe.capm module using a hand example
# it checks if the function correctly computes the cost of equity given the numbers
def test_cost_of_equity_hand_example():
    # 0.025 + 1.2 * 0.05 = 0.085
    assert cost_of_equity(rf=0.025, beta=1.2, mrp=0.05) == pytest.approx(0.085)

# test the cost of equity function from the coe.capm module using a hand example with a pandas Series
# it uses two different betas and checks if the function computes correct cost for each
def test_cost_of_equity_works_on_series():
    betas = pd.Series({"SAP.DE": 1.0, "SIE.DE": 0.8})
    result = cost_of_equity(rf=0.02, beta=betas, mrp=0.05)
    # 0.02 + 1.0 * 0.05 = 0.07 ; 0.02 + 0.8 * 0.05 = 0.06
    assert result["SAP.DE"] == pytest.approx(0.07)
    assert result["SIE.DE"] == pytest.approx(0.06)
