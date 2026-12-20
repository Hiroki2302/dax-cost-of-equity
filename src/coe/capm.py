"""CAPM cost of equity."""

import pandas as pd


# compute the CAPM cost of equity from the risk-free rate, beta and the market risk premium.
def cost_of_equity(rf: float, beta: float, mrp: float) -> float:
    """Compute the CAPM cost of equity.

    Formula:
        k_e = rf + beta * MRP

    Args:
        rf: Annual risk-free rate as a decimal (e.g. 0.025 for 2.5%).
        beta: Equity beta (raw or Blume-adjusted).
        mrp: Annual market risk premium as a decimal (e.g. 0.05 for 5%).

    Returns:
        Annual cost of equity as a decimal. Using only arithmetic operators
        means it also works element-wise for a pandas Series of betas.
    """
    return rf + beta * mrp


# return the CAPM risk-free rate (decimal) from the Bund yield on the valuation date.
def capm_risk_free(rates: pd.Series, valuation_date: str, method: str = "spot") -> float:
    """Return the annual CAPM risk-free rate as a decimal.

    Args:
        rates: 10y Bund yield in percent per annum, indexed by trading day.
        valuation_date: Date of the rate, "YYYY-MM-DD" (the sample end).
        method: "spot" = the yield on `valuation_date` (only method so far).

    Returns:
        The yield divided by 100, e.g. 3.34 -> 0.0334.

    Raises:
        ValueError: For an unknown method or a missing yield on that date.
    """
    if method != "spot":
        raise ValueError(f"Unknown CAPM rf method: {method!r}")
    date = pd.Timestamp(valuation_date)
    if date not in rates.index or pd.isna(rates.loc[date]):
        raise ValueError(f"No risk-free yield on {date.date()}")
    return float(rates.loc[date]) / 100


# add raw and Blume-adjusted costs of equity to every beta specification.
def cost_of_equity_table(results: pd.DataFrame, rf: float, mrp: float) -> pd.DataFrame:
    """Add the CAPM cost of equity to each row of the beta results.

    Args:
        results: Output of `coe.robustness.run_specifications`.
        rf: Annual risk-free rate, decimal.
        mrp: Annual market risk premium, decimal.

    Returns:
        New DataFrame: the specification keys, betas and flags, plus columns
        rf, mrp, coe_raw and coe_blume (annual, decimal).
    """
    columns = [
        "ticker",
        "name",
        "frequency",
        "window_years",
        "market",
        "beta_raw",
        "beta_blume",
        "n_obs",
        "low_n_obs",
        "full_window",
    ]
    table = results[columns].copy()
    table["rf"] = rf
    table["mrp"] = mrp
    table["coe_raw"] = cost_of_equity(rf, table["beta_raw"], mrp)
    table["coe_blume"] = cost_of_equity(rf, table["beta_blume"], mrp)
    return table


# turn the per-company beta dispersion into a cost of equity dispersion.
def coe_dispersion(beta_dispersion: pd.DataFrame, rf: float, mrp: float) -> pd.DataFrame:
    """Translate each company's beta dispersion into cost of equity terms.

    The cost of equity is linear in beta with a positive slope (MRP), so
    min, max and median map directly (k_e = rf + beta * MRP) and the range
    and std scale by MRP. The specifications giving the extremes are the same.

    Args:
        beta_dispersion: Output of `coe.robustness.dispersion_summary`.
        rf: Annual risk-free rate, decimal.
        mrp: Annual market risk premium, decimal.

    Returns:
        One row per ticker: n_specs, coe_min, coe_max, coe_range,
        coe_median, coe_std (annual, decimal), spec_min, spec_max, n_flagged.
    """
    d = beta_dispersion
    return pd.DataFrame(
        {
            "n_specs": d["n_specs"],
            "coe_min": cost_of_equity(rf, d["min"], mrp),
            "coe_max": cost_of_equity(rf, d["max"], mrp),
            "coe_range": d["range"] * mrp,
            "coe_median": cost_of_equity(rf, d["median"], mrp),
            "coe_std": d["std"] * mrp,
            "spec_min": d["spec_min"],
            "spec_max": d["spec_max"],
            "n_flagged": d["n_flagged"],
        }
    )
