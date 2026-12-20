"""Charts: static PNGs (dpi 200) for the README and the LinkedIn post."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only, no window

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# Validated categorical slots 1-3 (light mode) and neutral inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, TEXT_2, GRID, REFERENCE = "#191919", "#666666", "#e6e6e6", "#9c9c9c"
DPI = 200

plt.rcParams.update(
    {
        "font.size": 9,
        "axes.edgecolor": TEXT_2,
        "axes.labelcolor": TEXT,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "legend.frameon": False,
    }
)


# save a figure as a PNG and close it.
def _save(fig: plt.Figure, path: Path) -> Path:
    """Save `fig` to `path` (PNG, dpi 200) and close it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# write a grey note under the title.
def _subtitle(ax: plt.Axes, text: str) -> None:
    """Write a short grey note just below the axes title."""
    ax.text(0, 1.01, text, transform=ax.transAxes, color=TEXT_2, fontsize=8, va="bottom")


# label a line at its last point instead of using a legend.
def _end_label(ax: plt.Axes, series: pd.Series, label: str, color: str, dy: float = 0) -> None:
    """Write `label` right of the last valid point of `series`, shifted `dy` points."""
    last = series.dropna()
    ax.annotate(
        label,
        (last.index[-1], last.iloc[-1]),
        xytext=(6, dy),
        textcoords="offset points",
        va="center",
        color=TEXT,
        fontsize=8,
    )


# plot each company's cost of equity range across specifications.
def plot_coe_ranges(
    coe_ranges: pd.DataFrame, names: dict, rf: float, mrp: float, path: Path
) -> Path:
    """Range plot: min-max cost of equity per company, dot at the median.

    Args:
        coe_ranges: Output of `coe.capm.coe_dispersion` (decimal values),
            normally built from non-flagged specifications only.
        names: Ticker -> company name.
        rf, mrp: Inputs used, shown in the note and as the beta = 1 line.
        path: Output PNG.
    """
    data = coe_ranges.sort_values("coe_median")
    pct = data[["coe_min", "coe_median", "coe_max"]] * 100
    y = np.arange(len(data))
    fig, ax = plt.subplots(figsize=(8, 10))
    ax.hlines(y, pct["coe_min"], pct["coe_max"], color=BLUE, linewidth=2, capstyle="round")
    ax.scatter(pct["coe_median"], y, s=36, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
    market = (rf + mrp) * 100
    ax.axvline(market, color=REFERENCE, linestyle="--", linewidth=1)
    ax.annotate(
        f"β = 1: {market:.2f}%",
        (market, len(data) - 0.5),
        xytext=(4, 0),
        textcoords="offset points",
        color=TEXT_2,
        fontsize=8,
    )
    ax.set_yticks(y, [f"{names.get(t, t)}" for t in data.index])
    ax.set_ylim(-0.8, len(data) - 0.2)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Cost of equity (% p.a.)")
    ax.set_title("Cost of equity of DAX 40 firms depends on how beta is estimated", pad=26)
    _subtitle(
        ax,
        "Line: min to max across beta specifications; dot: median. Excludes flagged "
        "specifications (low n_obs, incomplete window).\n"
        f"CAPM: rf {rf:.2%} (10y Bund, 2026-11-30) + β × MRP {mrp:.2%} (Damodaran, Germany).",
    )
    return _save(fig, path)


# plot how much each estimation choice moves beta on average.
def plot_sensitivity(sensitivity: pd.DataFrame, path: Path) -> Path:
    """Horizontal bars: mean |change in beta| per estimation choice.

    Args:
        sensitivity: Output of `coe.robustness.sensitivity_summary`.
        path: Output PNG.
    """
    labels = {
        "frequency": "Return frequency\n(daily / weekly / monthly)",
        "window_years": "Estimation window\n(2y / 5y)",
        "market": "Market proxy\n(DAX / STOXX Europe 600)",
        "adjustment": "Adjustment\n(raw / Blume)",
    }
    data = sensitivity["mean_abs_change"].sort_values()
    fig, ax = plt.subplots(figsize=(7, 3.2))
    y = np.arange(len(data))
    ax.barh(y, data.to_numpy(), height=0.6, color=BLUE)
    for yi, value in zip(y, data, strict=True):
        ax.annotate(
            f"{value:.2f}",
            (value, yi),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            color=TEXT,
            fontsize=9,
        )
    ax.set_yticks(y, [labels.get(d, d) for d in data.index])
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, data.max() * 1.15)
    ax.set_xlabel("Mean absolute change in beta when only this choice varies")
    ax.set_title("Return frequency moves beta the most", pad=26)
    _subtitle(
        ax,
        "Averaged over 40 DAX firms and all other specifications. Frequency has three "
        "options (range across them), the others two.",
    )
    return _save(fig, path)


# compare daily and monthly betas of the same firms in a scatter plot.
def plot_daily_vs_monthly(results: pd.DataFrame, path: Path, market: str = "^GDAXI") -> Path:
    """Scatter: raw 5-year beta from daily vs. monthly returns, one dot per firm.

    Flagged estimates (e.g. incomplete window) are excluded. The five firms
    farthest from the 45-degree line are labelled.
    """
    keep = (
        (results["window_years"] == 5)
        & (results["market"] == market)
        & ~results["low_n_obs"]
        & results["full_window"]
    )
    wide = results[keep].pivot(index="ticker", columns="frequency", values="beta_raw")
    wide = wide.dropna(subset=["daily", "monthly"])
    fig, ax = plt.subplots(figsize=(6, 6))
    low = min(wide["daily"].min(), wide["monthly"].min()) - 0.1
    high = max(wide["daily"].max(), wide["monthly"].max()) + 0.1
    ax.plot([low, high], [low, high], color=REFERENCE, linestyle="--", linewidth=1)
    ax.annotate(
        "same beta",
        (high, high),
        xytext=(-4, -12),
        textcoords="offset points",
        ha="right",
        color=TEXT_2,
        fontsize=8,
    )
    ax.scatter(wide["daily"], wide["monthly"], s=40, color=BLUE, edgecolor="white", linewidth=1.5)
    gap = (wide["monthly"] - wide["daily"]).abs().sort_values(ascending=False)
    for ticker in gap.index[:5]:
        ax.annotate(
            ticker.removesuffix(".DE"),
            (wide.loc[ticker, "daily"], wide.loc[ticker, "monthly"]),
            xytext=(5, 3),
            textcoords="offset points",
            color=TEXT,
            fontsize=8,
        )
    ax.set_xlim(low, high)
    ax.set_ylim(low, high)
    ax.set_aspect("equal")
    ax.set_xlabel("Beta from daily returns")
    ax.set_ylabel("Beta from monthly returns")
    ax.set_title("Same firms, same 5 years: daily vs. monthly beta", pad=26)
    _subtitle(
        ax, f"Raw OLS beta vs. DAX, 5-year window. {len(wide)} firms (flagged estimates excluded)."
    )
    return _save(fig, path)


# plot the total return of the two market proxies, both starting at 100.
def plot_market_indices(prices: pd.DataFrame, primary: str, broad: str, path: Path) -> Path:
    """Line chart: DAX and STOXX Europe 600 ETF total return, rebased to 100."""
    data = prices[[primary, broad]]
    rebased = data / data.bfill().iloc[0] * 100
    fig, ax = plt.subplots(figsize=(8, 4))
    for ticker, color, label, dy in [
        (primary, BLUE, "DAX", 6),
        (broad, ORANGE, "STOXX Europe 600 (ETF)", -6),
    ]:
        ax.plot(rebased.index, rebased[ticker], color=color, linewidth=1.5)
        _end_label(ax, rebased[ticker], label, color, dy)
    ax.axhline(100, color=REFERENCE, linewidth=0.8)
    ax.set_ylabel(f"Total return index ({data.index[0]:%d %b %Y} = 100)")
    ax.set_title("Market proxies: DAX vs. broad European index", pad=26)
    _subtitle(ax, "Daily adjusted closes (dividends reinvested), Xetra trading days.")
    return _save(fig, path)


# plot every stock's total return next to the DAX in a grid of small charts.
def plot_stock_grid(prices: pd.DataFrame, tickers: dict, primary: str, path: Path) -> Path:
    """Small multiples: each stock's total return vs. the DAX, both rebased to 100.

    Each panel starts at the stock's first price (later listings start later).
    Shared log scale, so equal vertical distances are equal percentage moves.
    """
    columns = 5
    rows = int(np.ceil(len(tickers) / columns))
    fig, axes = plt.subplots(rows, columns, figsize=(12, 2.0 * rows), sharex=True, sharey=True)
    for ax, (ticker, name) in zip(axes.flat, tickers.items(), strict=False):
        stock = prices[ticker].dropna()
        market = prices.loc[stock.index, primary]
        ax.plot(market.index, market / market.iloc[0] * 100, color=REFERENCE, linewidth=0.8)
        ax.plot(stock.index, stock / stock.iloc[0] * 100, color=BLUE, linewidth=1.1)
        ax.set_title(name, fontsize=8, fontweight="normal", pad=3)
        ax.set_yscale("log")
        ax.tick_params(labelsize=7)
    for ax in list(axes.flat)[len(tickers) :]:
        ax.set_visible(False)
    ticks = [25, 50, 100, 200, 400, 800, 1600]
    axes.flat[0].set_yticks(ticks, [str(t) for t in ticks])
    axes.flat[0].minorticks_off()
    for ax in axes.flat:
        ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    fig.suptitle(
        "DAX 40 stocks: total return (blue) vs. DAX (grey), "
        "rebased to 100 at each stock's first price",
        x=0.01,
        y=0.998,
        ha="left",
        fontsize=11,
        fontweight="bold",
    )
    fig.text(
        0.01,
        0.981,
        "Log scale. Adjusted closes, 2 Jan 2020 (or listing date) to 30 Nov 2026.",
        color=TEXT_2,
        fontsize=8,
        va="top",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.972))
    return _save(fig, path)


# plot the two risk-free rates over time.
def plot_risk_free(risk_free: pd.DataFrame, path: Path) -> Path:
    """Line chart: 10y Bund yield and €STR (% p.a.), with the CAPM rf date marked."""
    fig, ax = plt.subplots(figsize=(8, 4))
    last = risk_free["bund10y"].dropna()
    bund_label = f"10y Bund (CAPM rf):\n{last.iloc[-1]:.2f}% on {last.index[-1]:%d %b %Y}"
    series = [("bund10y", BLUE, bund_label), ("estr", ORANGE, "€STR (excess returns)")]
    for column, color, label in series:
        ax.plot(risk_free.index, risk_free[column], color=color, linewidth=1.5)
        _end_label(ax, risk_free[column], label, color)
    ax.axhline(0, color=REFERENCE, linewidth=0.8)
    ax.scatter(
        [last.index[-1]],
        [last.iloc[-1]],
        s=40,
        color=BLUE,
        edgecolor="white",
        linewidth=1.5,
        zorder=3,
    )
    ax.set_ylabel("% p.a.")
    ax.set_title("Risk-free rates: negative until 2022, then a fast rise", pad=26)
    _subtitle(ax, "Bundesbank Svensson zero-coupon yield (10y) and ECB €STR, daily.")
    return _save(fig, path)


# plot annualized return against volatility for every stock and the market proxies.
def plot_return_vs_volatility(stats: pd.DataFrame, primary: str, broad: str, path: Path) -> Path:
    """Scatter: annualized mean daily return vs. annualized volatility.

    Stocks in blue; the two market proxies highlighted and labelled; the
    three stocks with the highest and the one with the lowest mean return, and
    the most volatile one, are labelled too.
    """
    stocks = stats.drop(index=[primary, broad])
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.axhline(0, color=REFERENCE, linewidth=0.8)
    ax.scatter(
        stocks["ann_vol"] * 100,
        stocks["ann_mean"] * 100,
        s=36,
        color=BLUE,
        edgecolor="white",
        linewidth=1.5,
        label="DAX 40 stocks",
    )
    for ticker, color, label in [(primary, ORANGE, "DAX"), (broad, AQUA, "STOXX Europe 600 (ETF)")]:
        ax.scatter(
            stats.loc[ticker, "ann_vol"] * 100,
            stats.loc[ticker, "ann_mean"] * 100,
            s=60,
            color=color,
            edgecolor="white",
            linewidth=1.5,
            zorder=3,
            label=label,
        )
    by_mean = stocks["ann_mean"].sort_values()
    highlight = [by_mean.index[0], *by_mean.index[-3:], stocks["ann_vol"].idxmax()]
    highlight = list(dict.fromkeys(highlight))  # unique, order kept
    for ticker in highlight:
        below = ticker == by_mean.index[0]  # lowest return: label under the dot
        ax.annotate(
            stocks.loc[ticker, "name"],
            (stocks.loc[ticker, "ann_vol"] * 100, stocks.loc[ticker, "ann_mean"] * 100),
            xytext=(5, -11 if below else 3),
            textcoords="offset points",
            color=TEXT,
            fontsize=8,
        )
    ax.set_xlabel("Annualized volatility (% p.a.)")
    ax.set_ylabel("Annualized mean return (% p.a.)")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title("Return vs. risk, 2020 to 2026", pad=26)
    _subtitle(ax, "Daily simple returns; mean × 252, std × √252; each stock from its first price.")
    return _save(fig, path)
