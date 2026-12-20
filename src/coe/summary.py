"""Summary tables for the report: cross-sectional beta statistics per specification."""

import itertools

import pandas as pd

SPEC_KEYS = ["frequency", "window_years", "market"]


# summarize the cross-section of betas, fit and observations for each specification.
def beta_summary_by_spec(results: pd.DataFrame) -> pd.DataFrame:
    """Describe the 40 betas of each frequency x window x market specification.

    Args:
        results: Output of `coe.robustness.run_specifications`.

    Returns:
        One row per specification with: n_firms (non-missing betas),
        mean_beta, median_beta, sd_beta, min_beta, max_beta (raw betas,
        equal-weighted across firms), mean_beta_blume, mean_r_squared,
        mean_n_obs and n_flagged (low n_obs or incomplete window).
    """
    flagged = results["low_n_obs"] | ~results["full_window"]
    grouped = results.assign(flagged=flagged).groupby(SPEC_KEYS)
    return grouped.agg(
        n_firms=("beta_raw", "count"),
        mean_beta=("beta_raw", "mean"),
        median_beta=("beta_raw", "median"),
        sd_beta=("beta_raw", "std"),
        min_beta=("beta_raw", "min"),
        max_beta=("beta_raw", "max"),
        mean_beta_blume=("beta_blume", "mean"),
        mean_r_squared=("r_squared", "mean"),
        mean_n_obs=("n_obs", "mean"),
        n_flagged=("flagged", "sum"),
    )


# compare raw betas of the same firms between each pair of return frequencies.
def frequency_comparison(
    results: pd.DataFrame, window_years: int = 5, market: str = "^GDAXI"
) -> pd.DataFrame:
    """Compare raw betas across return frequencies for one window and market proxy.

    Only firms with a complete window and enough observations in both
    frequencies are used, so the comparison is between the same firms.

    Args:
        results: Output of `coe.robustness.run_specifications`.
        window_years: Window used for the comparison.
        market: Market proxy used for the comparison.

    Returns:
        One row per frequency pair (a, b) with: n_firms, mean_diff (mean of
        beta_b - beta_a), mean_abs_diff, share_b_higher, pearson and
        spearman (correlation of the two betas across firms).
    """
    keep = (
        (results["window_years"] == window_years)
        & (results["market"] == market)
        & results["full_window"]
        & ~results["low_n_obs"]
    )
    wide = results[keep].pivot(index="ticker", columns="frequency", values="beta_raw")
    rows = []
    for a, b in itertools.combinations(["daily", "weekly", "monthly"], 2):
        pair = wide[[a, b]].dropna()
        diff = pair[b] - pair[a]
        rows.append(
            {
                "pair": f"{b} vs {a}",
                "window_years": window_years,
                "market": market,
                "n_firms": len(pair),
                "mean_diff": diff.mean(),
                "mean_abs_diff": diff.abs().mean(),
                "share_b_higher": (diff > 0).mean(),
                "pearson": pair[a].corr(pair[b]),
                "spearman": pair[a].corr(pair[b], method="spearman"),
            }
        )
    return pd.DataFrame(rows).set_index("pair")
