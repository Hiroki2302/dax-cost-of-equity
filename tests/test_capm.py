import pandas as pd
import pytest

from coe.capm import capm_risk_free, coe_dispersion, cost_of_equity, cost_of_equity_table


# test the cost of equity function from the coe.capm module using a hand example
# it checks if the function correctly computes the cost of equity given the numbers
def test_cost_of_equity_hand_example():
    # 0.025 + 1.2 * 0.05 = 0.085
    assert cost_of_equity(rf=0.025, beta=1.2, mrp=0.05) == pytest.approx(0.085)


# test the cost of equity func. from the coe.capm module using a hand example with a pandas Series
# it uses two different betas and checks if the function computes correct cost for each
def test_cost_of_equity_works_on_series():
    betas = pd.Series({"SAP.DE": 1.0, "SIE.DE": 0.8})
    result = cost_of_equity(rf=0.02, beta=betas, mrp=0.05)
    # 0.02 + 1.0 * 0.05 = 0.07 ; 0.02 + 0.8 * 0.05 = 0.06
    assert result["SAP.DE"] == pytest.approx(0.07)
    assert result["SIE.DE"] == pytest.approx(0.06)


def test_capm_risk_free_spot_converts_percent_to_decimal():
    rates = pd.Series([3.30, 3.34], index=pd.to_datetime(["2026-11-27", "2026-11-30"]))
    assert capm_risk_free(rates, "2026-11-30", "spot") == pytest.approx(0.0334)


def test_capm_risk_free_rejects_missing_date_and_unknown_method():
    rates = pd.Series([3.30], index=pd.to_datetime(["2026-11-27"]))
    with pytest.raises(ValueError):
        capm_risk_free(rates, "2026-11-30")  # no yield on that date
    with pytest.raises(ValueError):
        capm_risk_free(rates, "2026-11-27", "average")


def test_cost_of_equity_table_hand_example():
    results = pd.DataFrame(
        {
            "ticker": ["A"],
            "name": ["Alpha"],
            "frequency": ["weekly"],
            "window_years": [2],
            "market": ["^GDAXI"],
            "alpha": [0.001],
            "beta_raw": [1.5],
            "beta_blume": [1.335],
            "r_squared": [0.4],
            "n_obs": [104],
            "low_n_obs": [False],
            "full_window": [True],
        }
    )
    table = cost_of_equity_table(results, rf=0.03, mrp=0.04)
    # 0.03 + 1.5 * 0.04 = 0.09 ; 0.03 + 1.335 * 0.04 = 0.0834
    assert table.loc[0, "coe_raw"] == pytest.approx(0.09)
    assert table.loc[0, "coe_blume"] == pytest.approx(0.0834)
    assert "alpha" not in table.columns
    assert "alpha" in results.columns  # input not modified


def test_coe_dispersion_hand_example():
    beta_dispersion = pd.DataFrame(
        {
            "n_specs": [24],
            "min": [0.8],
            "max": [1.3],
            "range": [0.5],
            "median": [1.0],
            "std": [0.1],
            "spec_min": ["daily|5y|^GDAXI|raw"],
            "spec_max": ["monthly|2y|EXSA.DE|raw"],
            "n_flagged": [4],
        },
        index=pd.Index(["A"], name="ticker"),
    )
    row = coe_dispersion(beta_dispersion, rf=0.03, mrp=0.04).loc["A"]
    # min 0.03 + 0.8*0.04 = 0.062, max 0.03 + 1.3*0.04 = 0.082, range 0.5*0.04 = 0.02
    assert row["coe_min"] == pytest.approx(0.062)
    assert row["coe_max"] == pytest.approx(0.082)
    assert row["coe_range"] == pytest.approx(0.02)
    assert row["coe_median"] == pytest.approx(0.07)
    assert row["coe_std"] == pytest.approx(0.004)
    assert row["spec_max"] == "monthly|2y|EXSA.DE|raw"
