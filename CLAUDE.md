# CLAUDE.md — DAX 40 Cost of Equity Estimator

## Project context
- Portfolio project for a M.Sc. Management Science student (Goethe University Frankfurt, finance focus).
- Purpose: a CV-ready GitHub repository + a LinkedIn post. Target roles: finance industry, corporate finance departments, data analytics.
- Part of a weekly series managed in a separate repository (`portfolio-hub`). Week 1 question:
  **"How much do DAX firms' betas (and costs of equity) change depending on estimation choices?"**
  Dimensions: return frequency (daily / weekly / monthly), estimation window (2y / 5y),
  market proxy (DAX vs. a broad European index), raw vs. Blume-adjusted beta.
- Week 2 will extend this to WACC and DCF. Keep code reusable for that, but do NOT build Week 2 features now.

## Work is organized by GitHub Issues
Milestone "Week 1 — Cost of Equity":
- #1 Project setup and data source check
- #2 Data pipeline: stock prices, index, Bund yield
- #3 Implement `simple_returns` and `estimate_beta` (user-written)
- #4 Robustness: frequency, window, market proxy, Blume adjustment
- #5 CAPM cost of equity and charts
- #6 README and LinkedIn post

At the start of a session I will tell you which issue we are working on.
Stay within that issue. Ideas outside its scope go to a "Future ideas" list in the README.

## About the owner (how to work with me)
- I can read Python and pandas, but my writing is rusty. Known gaps: slicing end-exclusivity,
  object aliasing (`b = a` is not a copy), `shift`, `cumprod`, look-ahead bias.
- **Explain to me in Japanese.** Code, comments, docstrings, README, commit messages, PR texts: **English**.
- When code uses `shift`, `.copy()`, slicing, `cumprod`, `resample`, `merge`/`join` alignment,
  add a one-line Japanese explanation in chat (not in the code) of what it does and why.
- Keep explanations short. Ask me before making big design decisions.

## Git and GitHub: I do it myself (important)
I am learning Git, so **I run every Git command that changes state myself**.
- You MUST NOT run: `git add`, `commit`, `push`, `pull`, `fetch`, `switch`, `checkout`, `merge`,
  `rebase`, `reset`, `restore`, `stash`, `rm`, `mv`, `tag`, `remote`, or delete/rename branches.
  (Also blocked in `.claude/settings.json`; do not try to work around it.)
- You MAY run read-only commands: `git status`, `git diff`, `git log`, `git branch` (list only), `git show`.
- **Commit checkpoints:** when a logical unit of work is done and tests/lint pass, stop and tell me:
  1. which files to stage (explicit paths, not `git add .` unless truly everything belongs together)
  2. a proposed commit message (Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`)
  3. one line in Japanese on what this commit contains
  4. the ready-to-paste commands (PowerShell): `git add <paths>` and
     `git commit -m "<subject>" -m "<trailer>"`
  Then wait until I tell you I committed.
- **When the issue is complete:** draft a PR title and description for me to paste on GitHub:
  Summary / Changes / How to test / `Closes #N`.
- If you notice I am on the wrong branch or have uncommitted changes that do not belong, tell me.

## Division of labor (code)
Functions marked USER-WRITES are written by me. For these, **do not implement the body**.
Instead provide: function signature with type hints, a docstring (inputs, output, formula),
a failing pytest with a small hand-checkable example, and up to 3 hints if I ask.
Review my implementation afterwards and point out bugs, but let me fix them.

USER-WRITES (Week 1):
- `src/coe/returns.py::simple_returns` — price DataFrame → simple returns (#3)
- `src/coe/beta.py::estimate_beta` — OLS beta (and alpha, R², n_obs) of stock vs. market excess returns (#3)

Changed: `src/coe/capm.py::cost_of_equity` (#5) is no longer USER-WRITES; Claude Code
writes all of #5 (decided 2026-12-20).

Claude Code may write everything else (data download, caching, resampling, loops over
specifications, plotting, tests, packaging).

One-line comment above each function: from #5 on (decided 2026-12-20), Claude Code writes
it for the functions it writes, in plain English (what the function does). Functions
I wrote keep my own comments; do not rewrite them.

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
- Every assumption (MRP source, rf series, dates, index) lives in `config.yaml`,
  never hard-coded in analysis code.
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
├── .claude/settings.json   # blocks Git write commands for Claude Code
├── README.md
├── pyproject.toml
├── .gitignore
├── config.yaml
├── src/coe/            # package: data.py, returns.py, beta.py, capm.py, plots.py
├── scripts/            # check_sources.py, run_pipeline.py (one command reproduces all results)
├── notebooks/          # exploration only; final logic lives in src/
├── tests/
├── report/             # research report: report_en.md and report_ja.md (Japanese by request)
├── outputs/figures/    # final charts used in README / LinkedIn
└── outputs/tables/
```
My weekly notes and learnings live in `portfolio-hub/weekly/week01.md`, not in this repository.

## Code style
- Python 3.12, managed with `uv` (Windows, PowerShell).
- Small functions with type hints and docstrings; pandas-first, no premature abstraction.
- `pytest` for tests, `ruff` for lint/format.
- Charts: matplotlib, clean and readable, titles and axis labels in English, saved as PNG (dpi 200).
