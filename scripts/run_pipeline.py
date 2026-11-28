"""Rebuild all data and results from scratch with one command.

Steps implemented so far:
    1. Raw data: download (or load from data/raw/) prices and risk-free rates.
    2. Processed data: one trading calendar, explicit missing values, saved to
       data/processed/; data quality summary saved to outputs/tables/.

Usage:
    uv run python scripts/run_pipeline.py            # reuse cached downloads
    uv run python scripts/run_pipeline.py --refresh  # download everything again
"""

import argparse

import pandas as pd

from coe.clean import build_processed
from coe.data import ROOT, load_config, load_raw_data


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


# it prints the quality table and lists the series that need attention
def print_quality(quality: pd.DataFrame) -> None:
    """Print the quality table and list the series that need attention."""
    print("\nData quality summary")
    with pd.option_context("display.max_rows", None, "display.width", 120):
        print(quality.to_string())
    attention = quality[(quality["gaps"] > 0) | ~quality["full_window"]]
    print("\nSeries with gaps or less history than the longest window:")
    print(attention.to_string() if len(attention) else "  none")


if __name__ == "__main__":
    main()
