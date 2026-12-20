import pandas as pd
import pytest

from coe.summary import beta_summary_by_spec, frequency_comparison


def _results() -> pd.DataFrame:
    # Two firms, three frequencies, one window and market.
    rows = []
    betas = {
        "A": {"daily": 0.8, "weekly": 1.0, "monthly": 1.2},
        "B": {"daily": 1.2, "weekly": 1.1, "monthly": 1.0},
    }
    for ticker, by_freq in betas.items():
        for frequency, beta in by_freq.items():
            rows.append(
                {
                    "ticker": ticker,
                    "frequency": frequency,
                    "window_years": 5,
                    "market": "M1",
                    "beta_raw": beta,
                    "beta_blume": 0.67 * beta + 0.33,
                    "r_squared": 0.3,
                    "n_obs": 60,
                    "low_n_obs": False,
                    "full_window": ticker == "A" or frequency != "monthly",
                }
            )
    return pd.DataFrame(rows)


def test_beta_summary_by_spec_hand_example():
    table = beta_summary_by_spec(_results())
    daily = table.loc[("daily", 5, "M1")]
    assert daily["n_firms"] == 2
    assert daily["mean_beta"] == pytest.approx(1.0)  # (0.8 + 1.2) / 2
    assert daily["min_beta"] == pytest.approx(0.8)
    assert table.loc[("monthly", 5, "M1"), "n_flagged"] == 1  # B: incomplete window


def test_frequency_comparison_hand_example():
    table = frequency_comparison(_results(), 5, "M1")
    weekly = table.loc["weekly vs daily"]
    # A: 1.0 - 0.8 = +0.2, B: 1.1 - 1.2 = -0.1
    assert weekly["n_firms"] == 2
    assert weekly["mean_diff"] == pytest.approx(0.05)
    assert weekly["mean_abs_diff"] == pytest.approx(0.15)
    assert weekly["share_b_higher"] == pytest.approx(0.5)
    # B's monthly beta is flagged -> only A in the monthly pairs
    assert table.loc["monthly vs daily", "n_firms"] == 1
