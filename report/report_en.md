# How Much Do Estimation Choices Move the Beta and Cost of Equity of DAX 40 Firms?

**Author:** Hiroki2302 · **Data as of:** 30 November 2026 · **Version:** December 2026
· [日本語版](report_ja.md)

> Education only, not investment advice. All numbers are reproducible with
> `uv run python scripts/run_pipeline.py` (see Appendix A).

---

## Abstract

The CAPM cost of equity, `k_e = r_f + β × MRP`, is a standard input in valuation and
capital budgeting. Of its three inputs, beta is the only one that is estimated
firm by firm, and estimating it requires several choices that textbooks rarely
pin down. I estimate the betas of all current DAX 40 constituents under 24
specifications: daily, weekly or monthly returns; a 2- or 5-year window; the DAX
or a broad European index as market proxy; and raw or Blume-adjusted betas. The
estimates are then translated into costs of equity with a 10-year Bund yield of
3.34 % and a market risk premium of 4.20 %.

**Main findings.** (1) The **return frequency** moves beta the most: changing only the
frequency changes beta by 0.27 on average, against 0.17 for the window, 0.14 for
the market proxy and 0.11 for the Blume adjustment. (2) The effect is **firm-specific,
not systematic**: monthly and daily 5-year betas differ by only +0.03 on average,
but by 0.17 in absolute terms per firm. (3) Using the broad European index raises
beta for 37 of 40 firms (by 0.11 on average in the weekly 5-year case). (4) For a
typical firm, the estimation choices alone move the cost of equity by **2.1
percentage points** (median range across 20 well-identified specifications;
up to 4.9 pp for Vonovia, Infineon and Rheinmetall). Estimation choices are
therefore not a technical detail: they matter as much as the debate about the
size of the market risk premium itself.

---

## 1. Introduction

### 1.1 Motivation

Discount rates drive valuations. In a discounted cash flow (DCF) model, a change of
one percentage point in the cost of equity often changes the equity value by 10 %
or more. Practitioners mostly derive the cost of equity from the Capital Asset
Pricing Model (CAPM; Sharpe, 1964; Lintner, 1965):

```
k_e = r_f + β_i × MRP
```

The risk-free rate `r_f` and the market risk premium `MRP` are common to all firms
in a market and are usually taken from a published source. Beta `β_i`, by contrast,
is estimated from each firm's own return history, and the estimate depends on
choices that differ between data providers, banks and textbooks:

- **Return frequency.** Daily returns give many observations; monthly returns are
  less affected by trading frictions. A widely used financial terminal defaults to
  two years of weekly returns; many data services use five years of monthly returns.
- **Estimation window.** A short window reflects the current business; a long window
  gives more observations but may mix in a firm that no longer exists in that form.
- **Market proxy.** The local index (DAX) or a broader index (here STOXX Europe 600).
- **Adjustment.** Raw OLS betas or betas shrunk towards 1, following Blume (1971, 1975).

### 1.2 Research question

> **How much do DAX firms' betas, and therefore their costs of equity, change
> depending on these estimation choices, and which choice matters most?**

### 1.3 Related literature

Blume (1971, 1975) shows that betas regress towards 1 over time, which motivates the
adjustment `0.67 × β_raw + 0.33`. Vasicek (1973) proposes a Bayesian shrinkage with
firm-specific weights. Scholes and Williams (1977) and Dimson (1979) show that betas
from high-frequency returns are biased when stocks trade non-synchronously with the
index, and propose estimators with lagged market returns. Damodaran publishes
implied equity risk premiums and country risk premiums that are widely used as MRP
inputs. This project does not test these estimators; it measures how far the
common practical choices move the estimate for one large-cap market.

### 1.4 Contribution

The analysis is deliberately simple and fully reproducible from open data: one
command downloads the data, estimates all 480 regressions (40 firms × 12
specifications, each with a raw and an adjusted beta) and writes every table and
figure in this report.

---

## 2. Data

### 2.1 Universe and sample

- **Firms:** the 40 DAX constituents as of 30 November 2026 (list and sources in
  `config.yaml`). The DAX did not change between the September 2026 review and the
  sample end; the December 2026 review takes effect on 21 December 2026.
- **Period:** 2 January 2020 to 30 November 2026, 1,762 Xetra trading days. The
  trading calendar is defined by the days on which the DAX has a value.
- **Late listings:** Siemens Energy (September 2020) and Daimler Truck (December 2021).
  Daimler Truck has just under five years of data (flagged in the 5-year results).

### 2.2 Sources

| Input | Source | Notes |
|---|---|---|
| Stock prices | Yahoo Finance (`yfinance`), daily adjusted closes | Dividends and splits included (total return) |
| Market proxy 1 | DAX (`^GDAXI`) | Performance (total return) index |
| Market proxy 2 | iShares STOXX Europe 600 UCITS ETF (`EXSA.DE`), Xetra | Adjusted close ≈ total return; total-return index not openly available |
| Short rate | €STR, ECB Data Portal, daily, ACT/360 | For excess returns in the beta regressions |
| Long rate | 10y Bund, Bundesbank Svensson zero-coupon yield, daily | CAPM risk-free rate |
| MRP | Damodaran, country risk premium table, July 2026 update | Germany: Aaa, country risk premium 0 |

Stock prices are dividend-adjusted because the DAX is a performance index; mixing
price returns with a total return index would bias alpha and, slightly, beta.

### 2.3 Data quality

Thirty-eight stocks, the DAX and both interest rates are complete. The ETF has one
missing day (Friday, 24 October 2025), which is kept as missing rather than filled:
a filled price creates an artificial zero return. The data quality summary is in
`outputs/tables/data_quality.csv`.

### 2.4 Descriptive statistics

The sample covers an unusual period: the COVID-19 crash in March 2020, the energy
and inflation shock of 2022, the fastest rate rise in the euro area's history and a
strong equity rally from 2023 (Figure 1).

![Figure 1: DAX vs. STOXX Europe 600 ETF](../outputs/figures/market_indices.png)

*Figure 1. Total return of the two market proxies, rebased to 100 on 2 January 2020.*

| Statistic (daily returns, annualized) | DAX | STOXX Europe 600 ETF | 40 stocks: median (min – max) |
|---|---|---|---|
| Total return over the sample | 89.6 % | 84.1 % | 57.2 % (−38.8 % – 742.7 %) |
| Mean return (× 252) | 11.1 % | 10.1 % | 12.5 % (−1.7 % – 41.1 %) |
| Volatility (× √252) | 19.9 % | 16.9 % | 30.0 % (20.6 % – 50.7 %) |
| Excess kurtosis | 12.0 | 16.0 | 7.7 (2.7 – 25.5) |
| Maximum drawdown | −38.8 % | −35.7 % | −52.4 % (−84.4 % – −34.8 %) |

*Table 1. Source: `outputs/tables/descriptive_stats.csv`.*

Three features matter for beta estimation. First, single stocks are about 1.5 times
as volatile as the DAX, so a large part of their risk is firm-specific: the average
R² of the beta regressions is only 0.26. Second, returns are fat-tailed (excess
kurtosis far above 0), so a few extreme days can move an OLS beta. Third, firms
followed very different paths (Figure 2): Rheinmetall rose more than eightfold,
while Vonovia, Zalando and Bayer lost value. Such regime changes make the
estimation window matter.

![Figure 2: Stock total returns vs. DAX](../outputs/figures/stock_prices.png)

*Figure 2. Each stock's total return (blue) against the DAX (grey), log scale.*

![Figure 3: Return vs. volatility](../outputs/figures/return_vs_volatility.png)

*Figure 3. Annualized mean return and volatility per stock, 2020–2026.*

Interest rates were negative until 2022 and then rose quickly (Figure 4). This is
why excess returns are computed with a daily short rate rather than a constant.

![Figure 4: Risk-free rates](../outputs/figures/risk_free_rates.png)

*Figure 4. 10y Bund (CAPM risk-free rate) and €STR (excess returns).*

---

## 3. Methodology

### 3.1 Returns and resampling

Simple returns `r_t = P_t / P_{t−1} − 1` are computed from period-end prices:

- **Daily:** every trading day.
- **Weekly:** the close on the last trading day of each Saturday-to-Friday week
  (Friday close; Thursday in a week whose Friday is a holiday, e.g. Good Friday).
- **Monthly:** the close on the last trading day of each month.

The same dates apply to every series, so stock and market returns always cover the
same days. A missing period-end price is not replaced by an earlier price; the two
affected returns are dropped.

### 3.2 Excess returns

Each period's risk-free return is the €STR compounded over exactly the trading days
the price return spans (a rolled overnight deposit, ACT/360):

```
r_f,period = Π_d (1 + €STR_{d−1} / 100 × days_d / 360) − 1
```

where `days_d` is the number of calendar days since the previous trading day. The
rate dated `d−1` is published on the morning of day `d`, so no information after the
close of `d` is used.

### 3.3 Windows

Windows of 2 and 5 years end at each frequency's last complete period on or before
30 November 2026 (daily and monthly: 30 November; weekly: Friday 27 November). A
window starts from the close of the period that contains the date `end − N years`,
which gives exactly 24 or 60 monthly and 104 or 260 weekly returns.

### 3.4 Beta estimation

For each firm `i` and specification, OLS on the excess returns:

```
(R_i − R_f)_t = α_i + β_i (R_m − R_f)_t + ε_t
```

Stock and market returns are aligned on common dates; observations with a missing
value are dropped pairwise, and the number of observations used (`n_obs`) is
reported. The Blume-adjusted beta is `0.67 × β_raw + 0.33 × 1`.

**Flags.** Results are kept but flagged when `n_obs` is below a minimum (daily 250,
weekly 52, monthly 36) or when the stock has no price at the window start. All 80
monthly 2-year estimates (24 observations) and Daimler Truck's 5-year estimates are
flagged. Tables contain every specification; figures and the cost of equity ranges
in Section 4.7 exclude flagged ones.

### 3.5 Cost of equity

```
k_e = r_f + β × MRP,   r_f = 3.34 %,   MRP = 4.20 %
```

- **r_f:** 10-year Bund zero-coupon yield on the valuation date (spot), so that only
  information available on 30 November 2026 is used.
- **MRP:** Germany's total equity risk premium in Damodaran's July 2026 table (the
  latest available on the valuation date): the mature market premium, plus a
  country risk premium of zero for an Aaa-rated country.

Both inputs are the same for every firm and specification. All differences in `k_e`
between specifications therefore come from beta: a beta difference of 0.5 is a cost
of equity difference of 0.5 × 4.20 % = 2.1 percentage points.

### 3.6 Measuring the effect of each choice

For each choice (frequency, window, market proxy, adjustment), I hold the other
three fixed and take the range of the firm's beta across the options of that
choice. Averaging over firms and over the combinations of the other choices gives
the mean absolute change in beta attributable to that choice. Frequency has three
options (the range across three values), the other choices two, so the frequency
figure is slightly larger by construction.

---

## 4. Results

### 4.1 The cross-section of betas

| Frequency | Window | Market | Mean β | Median β | SD | Min | Max | Mean R² | Mean n_obs |
|---|---|---|---|---|---|---|---|---|---|
| daily | 2y | DAX | 0.85 | 0.83 | 0.40 | 0.26 | 1.77 | 0.24 | 504 |
| daily | 5y | DAX | 0.91 | 0.85 | 0.34 | 0.41 | 1.60 | 0.29 | 1,274 |
| weekly | 2y | DAX | 0.90 | 0.90 | 0.36 | 0.26 | 1.54 | 0.29 | 104 |
| weekly | 5y | DAX | 0.95 | 0.92 | 0.35 | 0.38 | 1.67 | 0.30 | 260 |
| monthly | 2y | DAX | 0.88 | 0.84 | 0.53 | −0.26 | 2.12 | 0.21 | 24 ⚑ |
| monthly | 5y | DAX | 0.94 | 0.94 | 0.41 | 0.27 | 2.03 | 0.27 | 60 |
| daily | 2y | STOXX 600 | 1.00 | 0.96 | 0.42 | 0.40 | 1.95 | 0.22 | 502 |
| daily | 5y | STOXX 600 | 1.04 | 0.99 | 0.35 | 0.50 | 1.81 | 0.26 | 1,272 |
| weekly | 2y | STOXX 600 | 1.04 | 1.05 | 0.37 | 0.38 | 1.71 | 0.27 | 102 |
| weekly | 5y | STOXX 600 | 1.05 | 1.04 | 0.36 | 0.55 | 1.86 | 0.27 | 258 |
| monthly | 2y | STOXX 600 | 1.00 | 0.99 | 0.63 | −0.23 | 2.94 | 0.19 | 24 ⚑ |
| monthly | 5y | STOXX 600 | 1.06 | 1.00 | 0.47 | 0.17 | 2.42 | 0.25 | 60 |

*Table 2. Raw betas, equal-weighted across the 40 firms. ⚑ = flagged (fewer than 36
observations). Source: `outputs/tables/beta_summary_by_spec.csv`.*

Two patterns stand out. The cross-sectional dispersion is largest for monthly
2-year betas (SD 0.53–0.63, and even negative betas), which is what 24 observations
can deliver. And betas against the DAX average below 1 (0.85–0.95) while betas
against STOXX Europe 600 average about 1.0–1.06.

### 4.2 Which choice moves beta the most?

![Figure 5: Effect of each estimation choice](../outputs/figures/beta_sensitivity.png)

*Figure 5. Mean absolute change in beta when only one choice varies.
Source: `outputs/tables/beta_sensitivity.csv`.*

| Choice | Mean abs. change | Median | Max |
|---|---|---|---|
| Return frequency (daily / weekly / monthly) | 0.27 | 0.21 | 1.32 |
| Estimation window (2y / 5y) | 0.17 | 0.11 | 1.33 |
| Market proxy (DAX / STOXX Europe 600) | 0.14 | 0.12 | 0.82 |
| Adjustment (raw / Blume) | 0.11 | 0.10 | 0.64 |

*Table 3. Effect of each estimation choice on beta.*

The ranking is the same with the 2026-10-30 and the 2026-11-30 sample ends, so it
does not depend on one month of data.

### 4.3 Return frequency

| Comparison (5y, vs. DAX, 39 firms) | Mean diff. | Mean abs. diff. | Share higher | Pearson | Spearman |
|---|---|---|---|---|---|
| weekly vs. daily | +0.03 | 0.08 | 77 % | 0.97 | 0.96 |
| monthly vs. daily | +0.03 | 0.17 | 54 % | 0.86 | 0.86 |
| monthly vs. weekly | −0.01 | 0.14 | 41 % | 0.90 | 0.88 |

*Table 4. Beta of the second frequency minus the first, same firms and window.
Daimler Truck excluded (incomplete window). Source:
`outputs/tables/beta_frequency_comparison.csv`.*

![Figure 6: Daily vs. monthly beta](../outputs/figures/beta_daily_vs_monthly.png)

*Figure 6. Raw 5-year betas vs. DAX from daily and monthly returns.*

On average, monthly and daily betas are almost equal (+0.03), so there is no
systematic downward bias in daily betas for these liquid large caps. Weekly betas
are higher than daily ones for 77 % of firms, a mild sign of the non-synchronous
trading effect, but small (+0.03). The large frequency effect comes from individual
firms: the mean absolute difference between monthly and daily betas is 0.17,
and the rank correlation drops from 0.96 (weekly vs. daily) to 0.86 (monthly vs.
daily). Vonovia (0.83 daily vs. 1.31 monthly) and Hannover Re (0.64 vs. 0.27) are
the largest cases.

### 4.4 Estimation window

For weekly betas against the DAX, 2-year betas are on average 0.05 lower than 5-year
betas, but the mean absolute difference is 0.16. The largest changes reflect changes
in the business: Rheinmetall's 2-year beta is 0.88 higher than its 5-year beta,
consistent with its transformation into a defence growth stock after 2022; Zalando's
is 0.71 lower. When a firm changes, the window choice is a judgement about which
past is representative of the future, not a statistical detail.

### 4.5 Market proxy

Against STOXX Europe 600, betas are higher for 37 of 40 firms (by 0.11 on average for
weekly 5-year betas). The DAX itself was more volatile than the broad European index
(19.9 % vs. 16.9 % a year), so German stocks look riskier when measured against
Europe. Against the DAX, the equal-weighted average beta is below 1 because the DAX
is market-cap weighted: the largest constituents determine the index, and the
average of the smaller firms' betas need not equal 1.

### 4.6 Blume adjustment

The adjustment changes beta by `0.33 × |β_raw − 1|` by construction: little for SAP
(β ≈ 1), much for firms with very low or high raw betas. It also mechanically
reduces the dispersion across specifications, because all betas are pulled
towards 1.

### 4.7 From beta to cost of equity

![Figure 7: Cost of equity ranges](../outputs/figures/coe_ranges.png)

*Figure 7. Cost of equity per firm: minimum to maximum across the 20 unflagged
specifications (line) and median (dot). Source:
`outputs/tables/coe_dispersion_unflagged.csv`.*

- **Typical range:** the median firm's cost of equity spans **2.1 percentage
  points** across the unflagged specifications (interquartile range of the ranges:
  1.7–2.5 pp). Including the flagged monthly 2-year estimates, the median range is
  2.7 pp.
- **Widest ranges:** Vonovia (5.5 % – 10.3 %), Infineon (9.1 % – 13.5 %) and
  Rheinmetall (5.1 % – 9.5 %), each about 4.4–4.9 pp.
- **Narrowest ranges:** SAP (7.4 % – 8.2 %), Allianz (6.6 % – 7.4 %) and Daimler Truck,
  below 0.9 pp.
- **Level:** median costs of equity run from 5.6 % (Deutsche Börse) to 10.1 %
  (Infineon); a firm with β = 1 has 7.54 %.
- **Where the extremes come from:** the highest estimate of a firm uses the STOXX
  Europe 600 proxy in 38 of 40 cases, the lowest uses the DAX in 35 cases and a
  2-year window in 28 cases.

---

## 5. Discussion

### 5.1 Interpretation

The results support three practical conclusions.

1. **The choice of frequency is mainly a choice about noise.** For DAX large caps,
   daily betas are not systematically too low, but different frequencies produce
   different estimates for the same firm. With an average R² of about 0.26, a beta
   is estimated with considerable error, and each frequency samples that error
   differently.
2. **The window and the market proxy are economic choices.** A 2-year window bets
   that the recent business is representative; a 5-year window bets on stability.
   A DAX beta measures risk relative to a German investor's home market; a STOXX
   Europe 600 beta measures it relative to a diversified European investor. The
   proxy should match the investor whose required return is being estimated.
3. **The uncertainty is economically large.** A range of about 2 percentage points
   in the cost of equity is of the same order as the disagreement about the market
   risk premium itself. A valuation should therefore show its sensitivity to the
   beta specification, not just one number.

### 5.2 Limitations

- **Survivorship bias.** Today's constituents are applied backwards. Firms that left
  the DAX (e.g. Porsche SE, June 2026) are excluded; firms that joined later (e.g.
  HOCHTIEF) are included for the whole period.
- **A short and unusual sample.** 2020–2026 includes the COVID-19 crash, the 2022
  energy and rate shock and a defence rally. Betas from this period may not be
  representative of the future.
- **Market proxy.** The broad European proxy is an ETF (0.20 % TER, tracking error),
  not the total return index itself.
- **No standard errors.** Estimation uncertainty within a specification (the
  standard error of each beta) is not reported; the ranges show uncertainty
  *across* specifications only.
- **MRP and r_f are held fixed.** The MRP is derived from a US-based implied premium
  and applied to euro cash flows, and it is the July 2026 estimate rather than a
  value dated 30 November 2026. Both inputs shift all costs of equity by the same
  amount and do not affect the comparison across specifications.
- **Blume weights are fixed** (0.67 / 0.33) rather than estimated, and the analysis
  ignores leverage differences between firms (relevant for unlevering in a WACC).

---

## 6. Conclusion

Estimating beta requires choices, and for DAX 40 firms these choices move beta by
0.1 to 0.3 on average and the cost of equity by about 2 percentage points for a
typical firm. The return frequency has the largest effect, but its effect is
firm-specific noise rather than a systematic bias. The window and the market proxy
are economic decisions that should be justified, not defaulted. A transparent
cost of equity should state its beta specification and report how sensitive the
result is to it. A natural next step is to carry these ranges into a WACC and a
DCF valuation and measure how far they move firm values.

---

## References

- Blume, M. E. (1971). On the assessment of risk. *Journal of Finance*, 26(1), 1–10.
- Blume, M. E. (1975). Betas and their regression tendencies. *Journal of Finance*, 30(3), 785–795.
- Damodaran, A. (2026). *Country default spreads and risk premiums*, July 2026 update.
  https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctrypremJuly26.xlsx (retrieved 20 December 2026).
- Dimson, E. (1979). Risk measurement when shares are subject to infrequent trading.
  *Journal of Financial Economics*, 7(2), 197–226.
- Lintner, J. (1965). The valuation of risk assets and the selection of risky investments in stock
  portfolios and capital budgets. *Review of Economics and Statistics*, 47(1), 13–37.
- Scholes, M., & Williams, J. (1977). Estimating betas from nonsynchronous data.
  *Journal of Financial Economics*, 5(3), 309–327.
- Sharpe, W. F. (1964). Capital asset prices: A theory of market equilibrium under conditions of
  risk. *Journal of Finance*, 19(3), 425–442.
- Vasicek, O. A. (1973). A note on using cross-sectional information in Bayesian estimation of
  security betas. *Journal of Finance*, 28(5), 1233–1239.

Data: Yahoo Finance (via `yfinance`), Deutsche Bundesbank (BBSIS, Svensson yields),
ECB Data Portal (€STR), STOXX index announcements (DAX composition).

---

## Appendix A. Reproduction

```
uv sync
uv run python scripts/run_pipeline.py --refresh   # download data and rebuild everything
uv run python -m pytest -q                         # tests
```

All assumptions (dates, tickers, market proxies, risk-free series, MRP, frequencies,
windows, minimum observations, Blume weights) are in `config.yaml`.

## Appendix B. Output files

| File (`outputs/tables/`) | Content |
|---|---|
| `beta_estimates.csv` | 480 rows: α, raw and Blume β, R², n_obs, flags per firm and specification |
| `beta_summary_by_spec.csv` | Table 2 |
| `beta_sensitivity.csv` | Table 3 |
| `beta_frequency_comparison.csv` | Table 4 |
| `beta_dispersion.csv` | Beta range per firm across all 24 specifications |
| `cost_of_equity.csv` | Cost of equity per firm and specification |
| `coe_dispersion.csv`, `coe_dispersion_unflagged.csv` | Cost of equity range per firm (all / unflagged specifications) |
| `descriptive_stats.csv` | Table 1 |
| `data_quality.csv` | Data availability per series |
