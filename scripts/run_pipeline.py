"""Rebuild all data and results from scratch with one command.

Steps implemented so far:
    1. Raw data: download (or load from data/raw/) prices and risk-free rates.
    2. Processed data: one trading calendar, explicit missing values, saved to
       data/processed/; data quality summary saved to outputs/tables/.
    3. Beta estimation for every specification (frequency x window x market
       proxy, raw and Blume-adjusted); results and summaries saved to
       outputs/tables/.
    4. CAPM cost of equity for every specification (rf = 10y Bund on the
       valuation date, MRP from config.yaml); tables saved to outputs/tables/.
    5. Descriptive statistics (outputs/tables/) and charts (outputs/figures/).
    6. Summary tables for the report (outputs/tables/).

Usage:
    uv run python scripts/run_pipeline.py            # reuse cached downloads
    uv run python scripts/run_pipeline.py --refresh  # download everything again
"""

import argparse

import pandas as pd

from coe.capm import capm_risk_free, coe_dispersion, cost_of_equity_table
from coe.clean import build_processed
from coe.data import ROOT, load_config, load_raw_data
from coe.describe import descriptive_stats
from coe.plots import (
    plot_coe_ranges,
    plot_daily_vs_monthly,
    plot_market_indices,
    plot_return_vs_volatility,
    plot_risk_free,
    plot_sensitivity,
    plot_stock_grid,
)
from coe.robustness import dispersion_summary, run_specifications, sensitivity_summary
from coe.summary import beta_summary_by_spec, frequency_comparison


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

    print("\n4) CAPM cost of equity")
    end = config["dates"]["end"]
    rf = capm_risk_free(risk_free["bund10y"], end, config["risk_free"]["capm_method"])
    mrp = config["mrp"]["value"]
    coe = cost_of_equity_table(results, rf, mrp)
    coe_ranges = coe_dispersion(dispersion, rf, mrp)
    coe.to_csv(tables_dir / "cost_of_equity.csv", index=False)
    coe_ranges.to_csv(tables_dir / "coe_dispersion.csv")
    print(f"  rf (10y Bund, {end}): {rf:.2%}   MRP: {mrp:.2%}   ({config['mrp']['source']})")
    print_coe(coe_ranges)
    print(f"  saved -> {tables_dir} (cost_of_equity, coe_dispersion .csv)")

    print("\n5) Descriptive statistics and charts")
    names = config["stocks"]["tickers"]
    primary, broad = config["market"]["primary"], config["market"]["broad"]
    market_names = {primary: "DAX", broad: "STOXX Europe 600 (ETF)"}
    stats = descriptive_stats(
        prices, config["estimation"]["periods_per_year"]["daily"], names | market_names
    )
    stats.to_csv(tables_dir / "descriptive_stats.csv")
    figures_dir = ROOT / "outputs" / "figures"
    clean_ranges = coe_dispersion(dispersion_summary(results, exclude_flagged=True), rf, mrp)
    saved = [
        plot_coe_ranges(clean_ranges, names, rf, mrp, figures_dir / "coe_ranges.png"),
        plot_sensitivity(sensitivity, figures_dir / "beta_sensitivity.png"),
        plot_daily_vs_monthly(results, figures_dir / "beta_daily_vs_monthly.png", primary),
        plot_market_indices(prices, primary, broad, figures_dir / "market_indices.png"),
        plot_stock_grid(prices, names, primary, figures_dir / "stock_prices.png"),
        plot_risk_free(risk_free, figures_dir / "risk_free_rates.png"),
        plot_return_vs_volatility(stats, primary, broad, figures_dir / "return_vs_volatility.png"),
    ]
    print(f"  saved -> {tables_dir / 'descriptive_stats.csv'}")
    print(f"  saved -> {figures_dir} ({', '.join(p.name for p in saved)})")

    print("\n6) Summary tables for the report")
    report_tables = {
        "beta_summary_by_spec.csv": beta_summary_by_spec(results),
        "beta_frequency_comparison.csv": frequency_comparison(results, 5, primary),
        "coe_dispersion_unflagged.csv": clean_ranges,
    }
    for file_name, table in report_tables.items():
        table.to_csv(tables_dir / file_name)
    print(f"  saved -> {tables_dir} ({', '.join(report_tables)})")


# it prints the quality table and lists the series that need attention
def print_quality(quality: pd.DataFrame) -> None:
    """Print the quality table and list the series that need attention."""
    print("\nData quality summary")
    with pd.option_context("display.max_rows", None, "display.width", 120):
        print(quality.to_string())
    attention = quality[(quality["gaps"] > 0) | ~quality["full_window"]]
    print("\nSeries with gaps or less history than the longest window:")
    print(attention.to_string() if len(attention) else "  none")


# print estimation counts, flags and two summary tables.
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


# print the companies whose cost of equity depends most on the estimation choices.
def print_coe(coe_ranges: pd.DataFrame) -> None:
    """Print the five widest cost of equity ranges across specifications, in %."""
    print("\n  Widest cost of equity ranges across specifications (% p.a.):")
    columns = ["coe_min", "coe_median", "coe_max", "coe_range"]
    top = coe_ranges.sort_values("coe_range", ascending=False)[columns].head(5)
    print((top * 100).round(2).to_string())
    median_range = coe_ranges["coe_range"].median() * 100
    print(f"  median range across the 40 companies: {median_range:.2f} percentage points")


if __name__ == "__main__":
    main()
