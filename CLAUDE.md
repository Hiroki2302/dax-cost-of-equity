# CLAUDE.md — DAX 40 Cost of Equity Estimator

## Project context
- Portfolio project for a M.Sc. Management Science student (Goethe University Frankfurt, finance focus).
- Purpose: a CV-ready GitHub repository + a LinkedIn post. Target roles: finance industry, corporate finance departments, data analytics.
- Part of a weekly series. Week 1 question:
  **"How much do DAX firms' betas (and costs of equity) change depending on estimation choices?"**
  Dimensions: return frequency (daily / weekly / monthly), estimation window (2y / 5y),
  market proxy (DAX vs. a broad European index), raw vs. Blume-adjusted beta.
- Week 2 will extend this to WACC and DCF. Keep code reusable for that, but do NOT build Week 2 features now.

## About the owner (how to work with me)
- I can read Python and pandas, but my writing is rusty. Known gaps: slicing end-exclusivity,
  object aliasing (`b = a` is not a copy), `shift`, `cumprod`, look-ahead bias.
- **Explain to me in Japanese.** Code, comments, docstrings, README, commit messages: **English**.
- When code uses `shift`, `.copy()`, slicing, `cumprod`, `resample`, `merge`/`join` alignment,
  add a one-line Japanese explanation in chat (not in the code) of what it does and why.
- Keep explanations short. Ask me before making big design decisions.

## Division of labor (important)
Functions marked USER-WRITES are written by me. For these, **do not implement the body**.
Instead provide: function signature with type hints, a docstring (inputs, output, formula),
a failing pytest with a small hand-checkable example, and up to 3 hints if I ask.
Review my implementation afterwards and point out bugs, but let me fix them.

USER-WRITES (Week 1):
- `src/coe/returns.py::simple_returns` — price DataFrame → simple returns
- `src/coe/beta.py::estimate_beta` — OLS beta (and alpha, R², n_obs) of stock vs. market excess returns
- `src/coe/capm.py::cost_of_equity` — CAPM: rf + beta × MRP

Claude Code may write everything else (data download, caching, resampling, loops over
specifications, plotting, tests, packaging).

Before each commit I add my own one-line comment above each function Claude wrote,
explaining it in my words. Do not write those comments for me; remind me if missing.

## Finance correctness rules
- No look-ahead: any signal or input must use information available at that date.
- Use dividend-adjusted (total return) prices for stocks, because the DAX (^GDAXI) is a performance
  (total return) index. Be consistent and state this in the README.
- Align stock and market returns on common dates before regression; drop NaNs explicitly
  and report the number of observations used.
- Use excess returns (minus risk-free) for beta estimation; convert the annual risk-free yield
  to the matching frequency and document the conversion.
- Weekly returns: state the weekday convention (e.g., Friday close).
- Annualize consistently and say how.
- Every assumption (MRP source, rf series, dates, index) lives in one config file
  (`config.yaml` or `src/coe/config.py`), never hard-coded in analysis code.
- Known limitation to document: survivorship bias (current DAX constituents applied backwards).
- Results are for education only, not investment advice — README disclaimer.

## Data rules
- Open data only for now (e.g., yfinance for prices, ECB Data Portal / Bundesbank for Bund yields,
  Damodaran's public data for the equity risk premium). No WRDS/Bloomberg/Refinitiv data.
- Never commit raw downloaded data. `data/` is git-ignored; commit only code that recreates it.
  Small derived result tables (e.g., final beta table as CSV) may be committed.
- Cache downloads locally so re-runs do not hit the APIs.
- If a source fails or its API changed, tell me and propose an alternative; do not silently switch.

## Repository structure
```
dax-cost-of-equity/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── .gitignore
├── config.yaml
├── src/coe/            # package: data.py, returns.py, beta.py, capm.py, plots.py
├── scripts/            # run_pipeline.py (one command reproduces all results)
├── notebooks/          # exploration only; final logic lives in src/
├── tests/
├── outputs/figures/    # final charts used in README / LinkedIn
├── outputs/tables/
└── docs/learning_log.md  # what I learned each day (I write this)
```

## Code style
- Python 3.12, managed with `uv` (Windows, PowerShell).
- Small functions with type hints and docstrings; pandas-first, no premature abstraction.
- `pytest` for tests, `ruff` for lint/format.
- Charts: matplotlib, clean and readable, titles and axis labels in English, saved as PNG (dpi 200).

## Git workflow
- Small, focused commits with clear messages (e.g., `feat: add weekly return resampling`).
- Show me the diff summary and wait for my OK before committing. Never push without asking.

## Scope discipline
- Stay within the current day's goal. If you see a good idea outside scope,
  add it to a "Future ideas" list in the README instead of implementing it.
