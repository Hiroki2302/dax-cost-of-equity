import numpy as np
import pandas as pd
import pytest

from coe.beta import blume_adjust
from coe.robustness import (
    dispersion_summary,
    run_specifications,
    sensitivity_summary,
    window_base_date,
    window_returns,
)

END = pd.Timestamp("2026-10-30")  # Friday, last trading day of October 2026
CALENDAR = pd.bdate_range("2020-01-01", END, name="date")


def test_blume_adjust_hand_example():
    # 0.67 * 1.5 + 0.33 = 1.335; a beta of 1 stays 1.
    assert blume_adjust(1.5, 0.67, 0.33) == pytest.approx(1.335)
    assert blume_adjust(1.0, 0.67, 0.33) == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("frequency", "years", "expected_n", "expected_base"),
    [
        ("monthly", 2, 24, "2024-10-31"),  # Oct 2024 close -> Nov 2024 ... Oct 2026
        ("monthly", 5, 60, "2021-10-29"),  # start 2021-10-30 is a Saturday
        ("weekly", 2, 104, "2024-11-01"),
        ("weekly", 5, 260, "2021-11-05"),
    ],
)
def test_window_has_expected_number_of_returns(frequency, years, expected_n, expected_base):
    code = {"monthly": "M", "weekly": "W-FRI"}[frequency]
    ends = CALENDAR.to_series().groupby(CALENDAR.to_period(code)).max()
    index = pd.DatetimeIndex(ends.to_numpy())[1:]  # return dates
    returns = pd.DataFrame({"A": 0.0}, index=index)
    base = window_base_date(index, END, years, frequency, "W-FRI")
    assert base == pd.Timestamp(expected_base)
    assert len(window_returns(returns, base, END)) == expected_n


def _config(end: pd.Timestamp = END) -> dict:
    return {
        "dates": {"start": "2020-01-01", "end": str(end.date())},
        "stocks": {"tickers": {"S1": "Stock One", "S2": "Stock Two"}},
        "market": {"primary": "M1", "broad": "M2"},
        "risk_free_short": {"day_count": "ACT/360"},
        "estimation": {
            "frequencies": ["daily", "weekly", "monthly"],
            "weekly_anchor": "W-FRI",
            "windows_years": [2, 5],
            "min_obs": {"daily": 250, "weekly": 52, "monthly": 36},
            "blume": {"w_raw": 0.67, "w_prior": 0.33},
        },
    }


def _inputs(calendar: pd.DatetimeIndex = CALENDAR) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(0)
    market = 100 * np.cumprod(1 + rng.normal(0, 0.01, len(calendar)))
    prices = pd.DataFrame(
        {
            "S1": 3 * market,  # same returns as M1 -> beta exactly 1
            "S2": 2 * market,
            "M1": market,
            "M2": market,
        },
        index=calendar,
    )
    prices.loc[:"2022-06-30", "S2"] = np.nan  # listed later: short 5y history
    risk_free = pd.DataFrame({"estr": 2.0}, index=calendar)
    return prices, risk_free


def test_run_specifications_shape_and_betas():
    prices, risk_free = _inputs()
    results = run_specifications(_config(), prices, risk_free)
    assert len(results) == 2 * 3 * 2 * 2  # tickers x frequencies x windows x markets
    assert results["beta_raw"].to_numpy() == pytest.approx(1.0)
    assert results["beta_blume"].to_numpy() == pytest.approx(1.0)
    assert results["alpha"].to_numpy() == pytest.approx(0.0, abs=1e-12)


def test_run_specifications_flags():
    prices, risk_free = _inputs()
    results = run_specifications(_config(), prices, risk_free).set_index(
        ["ticker", "frequency", "window_years", "market"]
    )
    monthly_2y = results.loc[("S1", "monthly", 2, "M1")]
    assert monthly_2y["n_obs"] == 24
    assert monthly_2y["low_n_obs"]
    assert not results.loc[("S1", "monthly", 5, "M1"), "low_n_obs"]
    # S2 starts 2022-07: complete 2y window, incomplete 5y window.
    assert results.loc[("S2", "weekly", 2, "M1"), "full_window"]
    assert not results.loc[("S2", "weekly", 5, "M1"), "full_window"]
    assert results.loc[("S1", "weekly", 5, "M1"), "full_window"]


def _results() -> pd.DataFrame:
    # One ticker, two windows (all else fixed): raw betas 1.2 and 0.8.
    return pd.DataFrame(
        {
            "ticker": ["A", "A"],
            "frequency": ["weekly", "weekly"],
            "window_years": [2, 5],
            "market": ["M1", "M1"],
            "beta_raw": [1.2, 0.8],
            "beta_blume": [blume_adjust(1.2), blume_adjust(0.8)],  # 1.134, 0.866
            "low_n_obs": [True, False],
            "full_window": [True, True],
        }
    )


def test_dispersion_summary_hand_example():
    row = dispersion_summary(_results()).loc["A"]
    assert row["n_specs"] == 4
    assert row["min"] == pytest.approx(0.8)
    assert row["max"] == pytest.approx(1.2)
    assert row["range"] == pytest.approx(0.4)
    assert row["spec_min"] == "weekly|5y|M1|raw"
    assert row["spec_max"] == "weekly|2y|M1|raw"
    assert row["n_flagged"] == 2  # raw and Blume version of the 2y estimate


def test_sensitivity_summary_hand_example():
    table = sensitivity_summary(_results())
    # Window: raw |1.2 - 0.8| = 0.4, Blume |1.134 - 0.866| = 0.268 -> mean 0.334
    assert table.loc["window_years", "mean_abs_change"] == pytest.approx(0.334)
    # Blume: |1.2 - 1.134| = 0.066, |0.8 - 0.866| = 0.066
    assert table.loc["adjustment", "mean_abs_change"] == pytest.approx(0.066)
    # Only one frequency and one market: no change.
    assert table.loc["frequency", "mean_abs_change"] == pytest.approx(0.0)
    assert table.index[0] == "window_years"  # sorted, largest effect first


def test_run_specifications_ends_each_frequency_at_last_complete_period():
    end = pd.Timestamp("2026-11-30")  # Monday: November complete, week incomplete
    prices, risk_free = _inputs(pd.bdate_range("2020-01-01", end, name="date"))
    results = run_specifications(_config(end), prices, risk_free)
    s1 = results[(results["ticker"] == "S1") & (results["market"] == "M1")]
    s1 = s1.set_index(["frequency", "window_years"])
    assert s1.loc[("daily", 2), "window_end"] == pd.Timestamp("2026-11-30").date()
    assert s1.loc[("weekly", 2), "window_end"] == pd.Timestamp("2026-11-27").date()
    assert s1.loc[("monthly", 2), "window_end"] == pd.Timestamp("2026-11-30").date()
    assert s1.loc[("weekly", 2), "n_obs"] == 104
    assert s1.loc[("weekly", 5), "n_obs"] == 260
    assert s1.loc[("monthly", 2), "n_obs"] == 24
    assert s1.loc[("monthly", 5), "n_obs"] == 60


def test_dispersion_summary_can_exclude_flagged():
    row = dispersion_summary(_results(), exclude_flagged=True).loc["A"]
    # Only the 5y estimate is not flagged: raw 0.8 and Blume 0.866.
    assert row["n_specs"] == 2
    assert row["min"] == pytest.approx(0.8)
    assert row["max"] == pytest.approx(0.866)
    assert row["n_flagged"] == 0
