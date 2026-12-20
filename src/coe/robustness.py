"""Robustness of beta: estimate every specification and summarize the dispersion."""

import itertools

import pandas as pd

from coe.beta import blume_adjust, estimate_beta
from coe.returns import (
    excess_returns,
    last_complete_period_end,
    period_code,
    period_end_prices,
    period_risk_free,
    simple_returns,
)

# Dimensions of one specification, in the order used in the output tables.
SPEC_DIMENSIONS = ["frequency", "window_years", "market", "adjustment"]


# Return the base date for an estimation window.
def window_base_date(
    index: pd.DatetimeIndex, end: pd.Timestamp, years: int, frequency: str, weekly_anchor: str
) -> pd.Timestamp:
    """Return the date of the starting price of an estimation window.

    The window nominally starts at `end - years`. The starting price is the
    close of the first period end whose period contains or follows that date,
    so a 2-year monthly window ending 2026-11-30 starts from the November 2024
    close and holds exactly 24 monthly returns (Dec 2024 to Nov 2026), even
    when the nominal start falls on a weekend or mid-period.

    Args:
        index: Period-end trading days of the return series.
        end: Last date of the window (inclusive).
        years: Window length in years.
        frequency: "daily", "weekly" or "monthly".
        weekly_anchor: Pandas weekly period code.

    Returns:
        The base date; returns dated after it and up to `end` form the window.
    """
    code = period_code(frequency, weekly_anchor)
    start_period = (end - pd.DateOffset(years=years)).to_period(code)
    candidates = index[index.to_period(code) >= start_period]
    if len(candidates) == 0:
        raise ValueError(f"No period end on or after the {years}y window start")
    return candidates[0]


# select returns dated in (base, end]: the first return starts at the base close.
def window_returns(returns: pd.DataFrame, base: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Select returns dated in (base, end]: the first return starts at the base close."""
    dates = returns.index
    return returns.loc[(dates > base) & (dates <= end)].copy()


# estimate beta for every ticker x frequency x window x market proxy.
def run_specifications(config: dict, prices: pd.DataFrame, risk_free: pd.DataFrame) -> pd.DataFrame:
    """Estimate beta for every ticker x frequency x window x market proxy.

    Per frequency: period-end prices -> simple returns -> minus the ESTR
    return of the same period (excess returns). Windows end at the frequency's
    last complete period on or before the sample end (see
    `last_complete_period_end`). Per window and market proxy: OLS beta of each
    stock's excess return on the proxy's excess return.

    Args:
        config: Parsed config.yaml.
        prices: Processed prices on the trading calendar (stocks and markets).
        risk_free: Processed rates on the same calendar; uses column "estr".

    Returns:
        One row per specification with columns: ticker, name, frequency,
        window_years, market, window_start (date of the starting price),
        window_end (per frequency), alpha (per period), beta_raw, beta_blume, r_squared,
        n_obs, min_obs, low_n_obs (n_obs < min_obs) and full_window (the
        stock has a price at the window's starting date or earlier).
    """
    est = config["estimation"]
    anchor = est["weekly_anchor"]
    end = pd.Timestamp(config["dates"]["end"])
    tickers = config["stocks"]["tickers"]
    markets = [config["market"]["primary"], config["market"]["broad"]]
    basis = int(config["risk_free_short"]["day_count"].split("/")[1])
    first_price = prices.apply(lambda col: col.first_valid_index())

    rows = []
    for frequency in est["frequencies"]:
        period_prices = period_end_prices(prices, frequency, anchor)
        rf = period_risk_free(risk_free["estr"], period_prices.index, basis)
        excess = excess_returns(simple_returns(period_prices), rf)
        window_end = last_complete_period_end(excess.index, end, frequency, anchor)
        for years, market in itertools.product(est["windows_years"], markets):
            base = window_base_date(excess.index, window_end, years, frequency, anchor)
            window = window_returns(excess, base, window_end)
            for ticker, name in tickers.items():
                fit = estimate_beta(window[ticker], window[market])
                rows.append(
                    {
                        "ticker": ticker,
                        "name": name,
                        "frequency": frequency,
                        "window_years": years,
                        "market": market,
                        "window_start": base.date(),
                        "window_end": window_end.date(),
                        "alpha": fit["alpha"],
                        "beta_raw": fit["beta"],
                        "beta_blume": blume_adjust(
                            fit["beta"], est["blume"]["w_raw"], est["blume"]["w_prior"]
                        ),
                        "r_squared": fit["r_squared"],
                        "n_obs": fit["n_obs"],
                        "min_obs": est["min_obs"][frequency],
                        "full_window": bool(first_price[ticker] <= base),
                    }
                )
    results = pd.DataFrame(rows)
    results.insert(
        results.columns.get_loc("min_obs") + 1,
        "low_n_obs",
        results["n_obs"] < results["min_obs"],
    )
    return results


# Stack raw and Blume-adjusted betas: one row per ticker and full specification.
def long_betas(results: pd.DataFrame) -> pd.DataFrame:
    """Stack raw and Blume-adjusted betas: one row per ticker and full specification.

    Adds `adjustment` ("raw" / "blume") and `flagged` (low_n_obs or not
    full_window), keeping only the columns needed for the summaries.
    """
    keys = ["ticker", "frequency", "window_years", "market"]
    flagged = results["low_n_obs"] | ~results["full_window"]
    base = results[keys].assign(flagged=flagged)
    stacked = pd.concat(
        [
            base.assign(adjustment="raw", beta=results["beta_raw"]),
            base.assign(adjustment="blume", beta=results["beta_blume"]),
        ],
        ignore_index=True,
    )
    return stacked[["ticker", *SPEC_DIMENSIONS, "beta", "flagged"]]


# return a short readable label of one specification.
def spec_label(row: pd.Series) -> str:
    """Short readable label of one specification, e.g. 'weekly|5y|^GDAXI|raw'."""
    return f"{row['frequency']}|{row['window_years']}y|{row['market']}|{row['adjustment']}"


# return a summary of companies' beta dispersion across all specifications.
def dispersion_summary(results: pd.DataFrame, exclude_flagged: bool = False) -> pd.DataFrame:
    """Summarize how much each company's beta varies across all specifications.

    By default all specifications (raw and Blume-adjusted) are included;
    `n_flagged` counts how many of them are flagged (low n_obs or incomplete
    window). With `exclude_flagged=True`, flagged specifications are dropped
    first (then `n_flagged` is 0), e.g. for charts.

    Returns:
        One row per ticker with: n_specs, min, max, range (max - min),
        median, std, spec_min, spec_max (labels of the extreme
        specifications) and n_flagged.
    """
    betas = long_betas(results).dropna(subset=["beta"])
    if exclude_flagged:
        betas = betas[~betas["flagged"]].copy()
    betas["spec"] = betas.apply(spec_label, axis=1)
    grouped = betas.groupby("ticker", sort=False)
    summary = grouped["beta"].agg(["count", "min", "max", "median", "std"])
    summary = summary.rename(columns={"count": "n_specs"})
    summary.insert(summary.columns.get_loc("max") + 1, "range", summary["max"] - summary["min"])
    summary["spec_min"] = betas.loc[grouped["beta"].idxmin(), ["ticker", "spec"]].set_index(
        "ticker"
    )["spec"]
    summary["spec_max"] = betas.loc[grouped["beta"].idxmax(), ["ticker", "spec"]].set_index(
        "ticker"
    )["spec"]
    summary["n_flagged"] = grouped["flagged"].sum()
    return summary


# Measure how much each estimation choice moves beta, holding the others fixed.
def sensitivity_summary(results: pd.DataFrame) -> pd.DataFrame:
    """Measure how much each estimation choice moves beta, holding the others fixed.

    For each dimension (frequency, window, market proxy, raw vs. Blume),
    every ticker and every combination of the other dimensions forms one
    group; the group's beta range (max - min across the dimension's choices)
    is the effect of that choice. Groups with a missing beta are skipped.

    Returns:
        One row per dimension with: n_groups, mean_abs_change,
        median_abs_change and max_abs_change, sorted by mean_abs_change.
    """
    betas = long_betas(results)
    rows = []
    for dimension in SPEC_DIMENSIONS:
        others = ["ticker", *[d for d in SPEC_DIMENSIONS if d != dimension]]
        groups = betas.groupby(others)["beta"]
        complete = groups.count() == groups.size()
        change = (groups.max() - groups.min())[complete]
        rows.append(
            {
                "dimension": dimension,
                "n_groups": len(change),
                "mean_abs_change": change.mean(),
                "median_abs_change": change.median(),
                "max_abs_change": change.max(),
            }
        )
    table = pd.DataFrame(rows).set_index("dimension")
    return table.sort_values("mean_abs_change", ascending=False)
