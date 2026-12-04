# Plan

Goal: one notebook that shows, from raw data, whether the quoting currency of a stock index should decide how it is hedged.
`handover/` holds proposals from a session without access to this repo; each step adopts or drops them and `handover/` is deleted once absorbed.

Principles for every step:

- The notebook tells the story; `src/hedging` holds code and constant declarations that would otherwise crowd it. A module is added when a step first needs it, one concern per module.
- The notebook imports package modules under short aliases (`from hedging import sources as src`) with `%autoreload 3`, so package edits apply without a kernel restart.
- An output cell is one simple call such as `art.table(...)`; formatting belongs in the package.
- Dependencies are added in the step that first imports them.
- The user approves each step, including any change to notebook presentation or names, before the next starts.

## Steps

### 0. Housekeeping — done

- Dependencies: pandas, numpy, matplotlib; dev: ipykernel, nbstripout.
- Package skeleton: hello-world `main()` and `[project.scripts]` removed.
- README: notebook name fixed, `data/processed/` dropped (no processed files are kept).

### 1. Sources and fetch cell — done

- `src/hedging/paths.py` and `src/hedging/artifacts.py` adopted from the sister repo (artifacts adds ipython and pillow, which it imports); the notebook's Paths subsection is gone.
- `src/hedging/sources.py`: `FRED_SERIES` (currency × 3M rate / 10y yield / FX) is the one home of the series ids, shown in Sources by `art.table` (`keep_output`); `fetch_fred()` downloads all of them.
- Fetch cell: the call is commented out; uncomment and run it to refresh.
- MSCI stays a manual download; pandas' `FileNotFoundError` names the missing file.
- Scratch export cells removed.

### 2. Load and align

- One month-end table: stock levels in USD, cash index per currency, FX as currency per USD.
- Replaces the enums, `iterate_dfs` and `make_cleaned_dataset` (which also raises pandas 3.1's `inplace` deprecation warning).
- The column names that replace the enums go to `src/hedging/columns.py`; the MSCI file name goes to `sources.py`.
- Check: the new table equals the old notebook's cleaned data on the same raw files. The old Sharpe of Japan in USD, 0.09804, belongs to the first data vintage; the refreshed FRED data revised the USD 3M history from 1997 and moved series ends.

### 3. Monthly building blocks

- Return of each index counted in each currency; forward P&L short x / long c; cash return of each currency.
- Asserts: the home-market forward is exactly 0; the hedged excess return agrees across investor currencies within 5 bp/month.
- Replaces the return table, the product hedge, the geometric-mean portfolio and the Sharpe/test cells.

### 4. Core test on stocks

- Per investor currency and index: regress the index return on the five forwards, HAC standard errors (adds statsmodels).
- Report: own-currency position and 95% CI, the position beyond the pattern shared by all indices, rank of the quoting currency as the best single hedge, change in volatility with a block-bootstrap CI (numpy first; `arch` only if that is clumsy).

### 5. Controls

- Positive: 10y government bonds as par-bond monthly returns from yields. The euro-area yield currently ends 2026-01, nine months before the others.
- Negative: forwards shifted in time by 24, 36 and 48 months.

### 6. Headline

- One table; one figure: position heatmaps for bonds and stocks side by side, CHF investor.
- Through `art`: a table is saved as CSV and shown by its own cell tagged `keep_output`, so nbstripout keeps the output; a figure is saved as PNG and included in markdown.

### 7. Walk-forward test

- Positions estimated on a rolling 60-month window up to t-1, applied in t; out-of-sample volatility against no hedge, full denomination hedge, 50% hedge.

### 8. CHF investor view

- Hedge ratios 0, 50 and 100%.

### 9. Conclusion and caveats

- Interbank rates stand in for forwards (no cross-currency basis); no costs or fees; monthly rebalancing; one sample; OECD monthly averages used as month-end values; the euro-area yield is an aggregate.
- Delete `handover/`.

## Later

- Stability over time: rolling own-currency position, 2002–2013 vs 2014–2025.

## Dropped

- Persisted processed CSVs and `MANIFEST.csv`: the notebook recomputes from raw in seconds, and git dates the raw files.
- Longer history, realistic weights, the portfolio placebo (test D, low power).
- pytest: the identity checks are asserts in the notebook. xlrd: the MSCI CSV is committed.
