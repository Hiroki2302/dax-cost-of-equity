"""Rebuild all data and results from scratch with one command.

Steps implemented so far:
    1. Raw data: download (or load from data/raw/) prices and risk-free rates.
    2. Processed data: one trading calendar, explicit missing values, saved to
       data/processed/; data quality summary saved to outputs/tables/.
    3. Beta estimation for every specification (frequency x window x market
       proxy, raw and Blume-adjusted); results and summaries saved to
       outputs/tables/.

Usage:
    uv run python scripts/run_pipeline.py            # reuse cached downloads
    uv run python scripts/run_pipeline.py --refresh  # download everything again
"""

import argparse

import pandas as pd

from coe.clean import build_processed
from coe.data import ROOT, load_config, load_raw_data
from coe.robustness import dispersion_summary, run_specifications, sensitivity_summary


# it runs the pipeline steps in order
def main() -> None:
    """Run the pipeline steps in order."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--refresh", action="store_true", help="ignore cached downloads")
    args = parser.parse_args()

    config = load_config()
    print("1) Raw data")
    raw = load_raw_data(config, refresh=args.refresh)
    for name, table in raw.items():
        print(
            f"  {name:<8} {table.index.min().date()} to {table.index.max().date()}, "
            f"rows={len(table)}, columns={table.shape[1]}"
        )

    print("\n2) Processed data")
    prices, risk_free, quality = build_processed(config, raw)
    processed_dir = ROOT / config["data"]["processed_dir"]
    processed_dir.mkdir(parents=True, exist_ok=True)
    prices.to_csv(processed_dir / "prices.csv")
    risk_free.to_csv(processed_dir / "risk_free.csv")
    quality_path = ROOT / "outputs" / "tables" / "data_quality.csv"
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    quality.to_csv(quality_path)
    print(
        f"  trading days: {len(prices)} ({prices.index.min().date()} to "
        f"{prices.index.max().date()}); raw stock dates dropped: "
        f"{len(raw['stocks'].index.difference(prices.index))}"
    )
    print(f"  saved -> {processed_dir} (prices.csv, risk_free.csv), {quality_path}")
    print_quality(quality)

    print("\n3) Beta estimation (robustness)")
    results = run_specifications(config, prices, risk_free)
    dispersion = dispersion_summary(results)
    sensitivity = sensitivity_summary(results)
    tables_dir = ROOT / "outputs" / "tables"
    results.to_csv(tables_dir / "beta_estimates.csv", index=False)
    dispersion.to_csv(tables_dir / "beta_dispersion.csv")
    sensitivity.to_csv(tables_dir / "beta_sensitivity.csv")
    print_betas(results, dispersion, sensitivity)
    print(f"  saved -> {tables_dir} (beta_estimates, beta_dispersion, beta_sensitivity .csv)")


# it prints the quality table and lists the series that need attention
def print_quality(quality: pd.DataFrame) -> None:
    """Print the quality table and list the series that need attention."""
    print("\nData quality summary")
    with pd.option_context("display.max_rows", None, "display.width", 120):
        print(quality.to_string())
    attention = quality[(quality["gaps"] > 0) | ~quality["full_window"]]
    print("\nSeries with gaps or less history than the longest window:")
    print(attention.to_string() if len(attention) else "  none")


# print estimateion counts, flags and two summary tables.
def print_betas(results: pd.DataFrame, dispersion: pd.DataFrame, sensitivity: pd.DataFrame) -> None:
    """Print estimation counts, flags and the two summary tables."""
    print(
        f"  specifications: {len(results)} rows, missing betas: "
        f"{results['beta_raw'].isna().sum()}, low_n_obs: {results['low_n_obs'].sum()}, "
        f"incomplete window: {(~results['full_window']).sum()}"
    )
    n_obs = results.groupby(["frequency", "window_years"])["n_obs"].agg(["min", "max"])
    print("\n  Observations per frequency and window:")
    print(n_obs.to_string())
    print("\n  Average beta change per estimation choice (others fixed):")
    print(sensitivity.round(3).to_string())
    print("\n  Largest beta ranges across specifications:")
    columns = ["min", "max", "range", "spec_min", "spec_max", "n_flagged"]
    top = dispersion.sort_values("range", ascending=False)[columns].head(5)
    print(top.round(2).to_string())


if __name__ == "__main__":
    main()
