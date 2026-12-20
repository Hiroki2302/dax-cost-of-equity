"""CAPM cost of equity."""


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
