import numpy as np
import pandas as pd

from coe.plots import plot_market_indices, plot_sensitivity


def test_plots_write_png_files(tmp_path):
    dates = pd.bdate_range("2024-01-01", periods=30, name="date")
    prices = pd.DataFrame(
        {"M1": np.linspace(100, 110, 30), "M2": np.linspace(50, 52, 30)}, index=dates
    )
    sensitivity = pd.DataFrame(
        {"mean_abs_change": [0.27, 0.17]}, index=pd.Index(["frequency", "market"])
    )
    for path in [
        plot_market_indices(prices, "M1", "M2", tmp_path / "markets.png"),
        plot_sensitivity(sensitivity, tmp_path / "sensitivity.png"),
    ]:
        assert path.exists()
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
