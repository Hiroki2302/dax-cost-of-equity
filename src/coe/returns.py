"""Return calculations."""

import pandas as pd


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Compute simple (arithmetic) returns from a price table.

    USER-WRITES (#3).

    Formula, per column and date t:
        r_t = P_t / P_{t-1} - 1

    Args:
        prices: Prices indexed by date (sorted ascending), one column per
            ticker. May contain NaN for missing prices.

    Returns:
        DataFrame with the same columns. The first date is dropped (no
        previous price). Other NaNs are NOT filled: a return is NaN if either
        P_t or P_{t-1} is missing. The input DataFrame must not be modified.
    """
    raise NotImplementedError
