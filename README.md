# How much do estimation choices move the cost of equity of DAX 40 firms?

The CAPM cost of equity is `k_e = rf + β × MRP`. Beta is the only input estimated from
each firm's own data, and estimating it takes choices that textbooks rarely pin down.
This project estimates the beta of every current DAX 40 firm in 24 ways and measures
how far those choices alone move beta and the cost of equity.

> Education only, not investment advice.

**Full write-up:** [research report (English)](report/report_en.md) ·
[日本語版](report/report_ja.md)

## Key results

Data to 30 Nov 2026; rf = 3.34 % (10y Bund), MRP = 4.20 % (Damodaran, Germany).

- **For a typical firm, estimation choices alone move the cost of equity by 2.1
  percentage points**: half the market risk premium itself (median across the 40 firms
  of each firm's min–max range over 20 well-identified specifications).
- **Return frequency moves beta the most.** Changing only one choice, others fixed:

  | Choice | Average change in beta |
  |---|---|
  | Return frequency (daily / weekly / monthly) | 0.27 |
  | Estimation window (2y / 5y) | 0.17 |
  | Market proxy (DAX / STOXX Europe 600) | 0.14 |
  | Blume adjustment (raw / adjusted) | 0.11 |

- **Choices differ in kind.** The broader STOXX Europe 600 proxy gives a higher beta in
  88 % of cases (mean +0.11): a systematic shift. Monthly vs. daily returns move beta up
  for some firms and down for others (higher in 51 % of cases, mean +0.02), so no fixed
  correction removes it. This is descriptive; no formal test is run.
- **Ranges differ by firm**: from 0.8 pp (SAP, Allianz) to 4.9 pp (Vonovia).
- **Why it matters**: for a growing perpetuity (g = 2 %, same cash flows), moving
  k_e from 6.4 % to 8.5 % around the typical 7.4 % lowers the equity value by about 32 %.

![Cost of equity ranges](outputs/figures/coe_ranges.png)

![Beta sensitivity](outputs/figures/beta_sensitivity.png)

## Approach

- **Universe**: the 40 DAX constituents as of 30 Nov 2026; daily total-return prices
  from Jan 2020 (Yahoo Finance).
- **Specifications**: 3 return frequencies × 2 windows × 2 market proxies × raw or
  Blume-adjusted = 24 betas per firm (480 OLS regressions on excess returns over €STR).
  The four 2-year monthly specifications have only 24 observations and are flagged;
  the cost of equity ranges use the other 20.
- **Cost of equity**: `k_e = rf + β × MRP` with one rf and one MRP for all firms, so all
  dispersion in k_e comes from beta.
- All assumptions (dates, tickers, sources, MRP) live in [`config.yaml`](config.yaml).

## Reproduce

Python 3.12, managed with [uv](https://docs.astral.sh/uv/).

```powershell
uv sync
uv run python scripts/run_pipeline.py            # reuses cached downloads in data/raw/
uv run python scripts/run_pipeline.py --refresh  # downloads everything again
uv run pytest
```

The pipeline downloads open data only (Yahoo Finance, Deutsche Bundesbank, ECB Data
Portal, Damodaran) and writes every table to `outputs/tables/` and every figure to
`outputs/figures/`. Downloaded data stays local (`data/` is git-ignored).

## Repository structure

```
config.yaml          every assumption (sample, tickers, sources, MRP)
src/coe/             data download and cleaning, returns, beta, CAPM, robustness, plots
scripts/             check_sources.py, run_pipeline.py (one command reproduces all results)
tests/               pytest suite
outputs/tables/      result tables (CSV)
outputs/figures/     charts (PNG)
report/              research report in English and Japanese
```

## Limitations

- **Survivorship bias**: today's constituents are applied backwards to 2020.
- **One period**: 2020–2026 includes COVID-19, a sharp rise in rates and a defence rally;
  results may differ in calmer periods.
- **No standard errors** are compared within a specification; the ranges show the
  effect of choices, not estimation uncertainty.
- Daily betas can be biased downwards for less liquid stocks (non-synchronous trading).

## How this was built

Built with [Claude Code](https://claude.com/claude-code) as an AI pair programmer: it
proposed the project structure, wrote most of the code, tests and charts, and explained
each step. I wrote the core functions `simple_returns` and `estimate_beta`, made the
design decisions and ran every Git command myself.

## Details

### Data

Rebuild all data from scratch: `uv run python scripts/run_pipeline.py --refresh`
(without `--refresh`, cached downloads in `data/raw/` are reused). All assumptions are in `config.yaml`.

**Prices**
- Source: Yahoo Finance via `yfinance`, daily adjusted closes (dividends and splits).
- Why adjusted: the DAX (`^GDAXI`) is a performance (total return) index, so stock returns must include dividends too.
- Broad European proxy: iShares STOXX Europe 600 ETF (`EXSA.DE`), adjusted close ≈ total return.
- Sample: 2020-01-02 to 2026-11-30 (fixed end date), 1762 Xetra trading days.
- Calendar: dates with a `^GDAXI` value; all series are reindexed to it.
- Missing prices are kept as NaN (no forward fill: a filled price creates an artificial zero return and biases beta towards zero).

**Risk-free rates**
- Beta estimation (excess returns): €STR, ECB Data Portal, daily, % p.a., ACT/360.
  - Per-period rate = rolled overnight deposit: `prod_d (1 + ESTR_{d-1}/100 * days_d/360) - 1` over the trading days in the period (`days_d` = calendar days since the previous trading day).
  - No look-ahead: the rate dated d-1 is published on the morning of d.
- CAPM rf (cost of equity): 10y German Bund, Bundesbank Svensson zero-coupon yield, daily, % p.a.; used as an annual rate.
  - Matches the long horizon of equity cash flows and an ERP measured against long-term government bonds.
- Missing rates: forward-filled for at most 5 trading days; longer gaps stay NaN (none in the sample).
- Rates were negative in 2020–2022 (€STR min −0.59 %, Bund 10y min −0.85 %); these are actual values.

**Universe and survivorship bias**
- DAX 40 constituents as of 2026-11-30 (list and sources in `config.yaml`); the December 2026 review takes effect on 2026-12-21, after the sample end.
- Limitation: today's constituents are applied backwards. Firms that left the DAX (e.g. Porsche SE, June 2026) are excluded, firms that joined later (e.g. HOCHTIEF, June 2026) are included for the full period → survivorship bias.

**Data quality** (`outputs/tables/data_quality.csv`)
- 38 of 40 stocks, `^GDAXI`, €STR and Bund 10y: complete, no missing days.
- `DTG.DE` (Daimler Truck): listed 2021-12-10 → just under 5 years of data, less than the 5-year window.
- `ENR.DE` (Siemens Energy): listed 2020-09 → NaN before, but enough for the 5-year window.
- `EXSA.DE`: one missing day (2025-10-24, a Friday), apparently a gap in the Yahoo data; relevant for Friday-based weekly returns.
- No rows on Xetra holidays (24/31 Dec), no days with stale prices across stocks.

### Beta estimation (robustness)

`uv run python scripts/run_pipeline.py` estimates every specification; all choices are in `config.yaml` (`estimation`).

**Specifications** (40 stocks × 12 = 480 regressions, each reported raw and Blume-adjusted)
- Return frequency: daily, weekly, monthly.
- Window: 2 and 5 years, ending at each frequency's last complete period on or before 2026-11-30: daily and monthly on 2026-11-30, weekly on Friday 2026-11-27 (the week of Monday 2026-11-30 is incomplete).
- Market proxy: DAX (`^GDAXI`) and STOXX Europe 600 ETF (`EXSA.DE`).
- Adjustment: raw OLS beta and Blume-adjusted beta `0.67 × raw + 0.33 × 1`.

**Method**
- Regression: `(R_i − R_f)_t = α + β (R_m − R_f)_t + ε_t`, OLS; α is per period (not annualized).
- Period prices: close on the last trading day of the period. Weekly periods end on Friday (`W-FRI`); in a week whose Friday is a Xetra holiday (e.g. Good Friday), Thursday's close is used for every series.
- A missing period-end price is not replaced by an earlier one (e.g. `EXSA.DE` on Friday 2025-10-24): the two affected returns are NaN, so stock and market returns always span the same days.
- Risk-free per period: €STR compounded over exactly the trading days the period's return spans (see "Risk-free rates" above).
- Window: starts from the close of the period containing `end − N years`, so a 2-year window has 24 monthly / 104 weekly returns and a 5-year window 60 / 260.
- Stock and market returns are aligned on common dates and NaNs dropped pairwise; `n_obs` reports the observations actually used.

**Flags** (results are kept, not dropped)
- `low_n_obs`: fewer observations than `min_obs` (daily 250, weekly 52, monthly 36). Every monthly 2-year estimate (24 obs) is flagged.
- `full_window = False`: the stock has no price at the window start. Only `DTG.DE` in the 5-year windows (listed 2021-12-10, just under 5 years of data).

**Outputs** (`outputs/tables/`)
- `beta_estimates.csv`: one row per ticker × frequency × window × market proxy: α, raw and Blume β, R², `n_obs`, flags.
- `beta_dispersion.csv`: per company, the beta across all 24 specifications (12 × raw/Blume): min, max, range, median, std, the specifications giving the min and max, number of flagged specifications.
- `beta_sensitivity.csv`: per estimation choice, the beta change when only that choice varies (others fixed), averaged over companies and other specifications. For frequency (three options) the change is the range across the three, so it is not strictly comparable with the two-option choices.

**Caveat**
- Daily betas can be biased downwards for less liquid stocks (non-synchronous trading): a stock that reacts to market news with a delay shows a lower same-day co-movement.

### Cost of equity (CAPM)

`k_e = rf + β × MRP`, annual, for every specification and both raw and Blume-adjusted betas.

- **rf = 3.34 %**: 10y German Bund (Bundesbank Svensson zero-coupon yield) on the valuation date 2026-11-30 (spot, only information available on that date).
- **MRP = 4.20 %**: Germany's total equity risk premium in Damodaran's country risk premium table, July 2026 update (latest available on 2026-11-30): mature market premium, plus a country risk premium of 0 for Germany (Moody's Aaa). [Source](https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctrypremJuly26.xlsx), retrieved 2026-12-20.
- rf and MRP are the same for all companies and specifications, so the dispersion in k_e comes only from beta: a beta range of 0.5 is a k_e range of 0.5 × 4.20 % = 2.1 percentage points.

**Outputs** (`outputs/tables/`)
- `cost_of_equity.csv`: one row per ticker × frequency × window × market proxy: raw and Blume β, rf, MRP, `coe_raw`, `coe_blume`, flags.
- `coe_dispersion.csv`: per company, k_e across all 24 specifications: min, max, range, median, std and the specifications giving the min and max.

### Descriptive statistics and figures

`outputs/tables/descriptive_stats.csv`: per stock and market proxy, over the full sample from its first price: total return, annualized mean (daily mean × 252) and volatility (daily std × √252) of simple returns, skewness, excess kurtosis, worst and best day, maximum drawdown (fall from the running maximum price).

Figures (`outputs/figures/`, PNG, dpi 200):

| File | Shows |
|---|---|
| `coe_ranges.png` | Cost of equity per firm: min–max across beta specifications, median dot; flagged specifications excluded |
| `beta_sensitivity.png` | Mean absolute change in beta per estimation choice |
| `beta_daily_vs_monthly.png` | Raw 5-year beta vs. DAX from daily vs. monthly returns |
| `market_indices.png` | DAX vs. STOXX Europe 600 ETF total return, rebased to 100 |
| `stock_prices.png` | Each stock's total return vs. the DAX (small multiples, log scale) |
| `risk_free_rates.png` | 10y Bund (CAPM rf) and €STR (excess returns) |
| `return_vs_volatility.png` | Annualized mean return vs. volatility per stock |


## Future ideas

- Dimson (1979) beta with lagged market returns to correct the non-synchronous trading bias in daily betas.
- Vasicek (Bayesian) shrinkage as an alternative to the fixed Blume weights.
- Rolling-window betas to show how estimates move over time.
- CAPM rf as a 3-month average of Svensson yields (IDW S1 practice) instead of the spot yield.
