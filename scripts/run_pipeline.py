"""Rebuild all data and results from scratch with one command.

Steps implemented so far:
    1. Raw data: download (or load from data/raw/) prices and risk-free rates.

Usage:
    uv run python scripts/run_pipeline.py            # reuse cached downloads
    uv run python scripts/run_pipeline.py --refresh  # download everything again
"""

import argparse

from coe.data import load_config, load_raw_data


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


if __name__ == "__main__":
    main()
