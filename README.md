# weekprj_week1_dax-cost-of-equity

- CLAUDE.md : the file for claude.

## Data

<!-- draft from #2, to be rewritten in #6 -->

Rebuild all data from scratch: `uv run python scripts/run_pipeline.py --refresh`
(without `--refresh`, cached downloads in `data/raw/` are reused). All assumptions are in `config.yaml`.

**Prices**
- Source: Yahoo Finance via `yfinance`, daily adjusted closes (dividends and splits).
- Why adjusted: the DAX (`^GDAXI`) is a performance (total return) index, so stock returns must include dividends too.
- Broad European proxy: iShares STOXX Europe 600 ETF (`EXSA.DE`), adjusted close ≈ total return.
- Sample: 2020-01-02 to 2026-10-30 (fixed end date), 1741 Xetra trading days.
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
- DAX 40 constituents as of 2026-10-30 (list and sources in `config.yaml`).
- Limitation: today's constituents are applied backwards. Firms that left the DAX (e.g. Porsche SE, June 2026) are excluded, firms that joined later (e.g. HOCHTIEF, June 2026) are included for the full period → survivorship bias.

**Data quality** (`outputs/tables/data_quality.csv`)
- 38 of 40 stocks, `^GDAXI`, €STR and Bund 10y: complete, no missing days.
- `DTG.DE` (Daimler Truck): listed 2021-12-10 → 4.9 years of data, less than the 5-year window.
- `ENR.DE` (Siemens Energy): listed 2020-09 → NaN before, but enough for the 5-year window.
- `EXSA.DE`: one missing day (2025-10-24, a Friday), apparently a gap in the Yahoo data; relevant for Friday-based weekly returns.
- No rows on Xetra holidays (24/31 Dec), no days with stale prices across stocks.
