# Plan

Goal: one notebook that shows, from raw data, whether the quoting currency of a stock index should decide how it is hedged.
`handover/` holds proposals from a session without access to this repo; each step adopts or drops them and `handover/` is deleted once absorbed.

Principles for every step:

- The notebook tells the story; `src/hedging` holds code and constant declarations that would otherwise crowd it. A module is added when a step first needs it, one concern per module.
- The notebook imports package modules under short aliases (`from hedging import sources as src`) with `%autoreload 3`, so package edits apply without a kernel restart.
- An output cell is one simple call such as `art.table(...)`; formatting belongs in the package.
- A caveat sits in the notebook section where its assumption is made; only study-wide caveats go to the conclusion.
- Figure and table captions go below the figure or table.
- The notebook claims only what it computes or derives; no references to checks outside it.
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

### 2. Load and align — done

- `pan.processed_sources()` → `PROCESSED_SOURCES`: column groups `stocks` (markets), `cash` and `fx` (currencies), one row per MSCI month-end where every series has a value; every later table is derived from it.
- `columns.py` holds `CURRENCIES` and `MARKETS`; `sources.py` gained the MSCI file and column names, the FX quote direction and the readers.
- Removed the enums, the old loading cells and the old analysis cells (return table, product hedge, geometric-mean portfolio, 6×6 hedged-vs-unhedged plot, Sharpe/test), which depended on the enums. The plot removal was not asked for; it comes back in step 3.
- Checked against the old notebook's cleaned data on the same raw files: same 285 month-ends, month-to-month ratios equal to 2e-16.

### 3. Monthly returns — done

- `returns.py`: `UNHEDGED_RETURNS` (investor × market), `FORWARD_RETURNS` (investor × short currency; monthly 1-month forward, linear P&L, zero at home), `DENOMINATION_HEDGED_RETURNS` (unhedged plus the forward shorting the market's denomination currency). `columns.py` gained `DENOMINATION`.
- No asserts: the home forward is zero by construction, and the "5 bp/month" agreement across investor currencies fails for forwards in about 70% of months.
- The 6×6 hedged-vs-unhedged plot is back (`plots.py`), now with the forward hedge; saved through `art.figure(..., save=...)`, shown by a markdown image cell with a caption below it.
- The forward-pricing caveats (3M rate for 1M forwards, no cross-currency basis, look-ahead from OECD monthly averages) sit at the forward section, stated as assumptions without numbers the notebook does not compute.
- Checked against `handover/v2/prep.py` on the same raw files: equal to 7e-16.

### 4. Risk-minimising currency hedges — in progress

- Done (1): why minimise risk. Posit zero expected forward return, so a hedge changes only risk and the best-Sharpe hedge is the least-volatile one; without the premise it would add a bet on expected returns. `FORWARD_MEAN_RETURNS` (Table 1): mean, standard error and t of the 15 forwards.
- Done (2): each investor's own hedge. `INVESTOR_HEDGES` (Table 2): OLS of the index return counted in investor currency c on the five forwards long c / short k; the hedge enters the opposite of the fitted combination, shown as currency exposure (positive buys, negative sells), rows sum to 0. The five forwards span every currency trade.
- Done (3): read from Table 2, no reference currency: within each index the rows nearly coincide except the investor's own currency, about one above the column (buying back the own currency for the holding's value); hedging by denomination would show -1 in the quoting currency's column and +1 in the own currency.
- Done: corollary on buying with borrowed money: a loan in any currency or basket equals an own-currency loan plus forwards the hedge buys back, so loan plus hedge is the same whatever the loan currency; with the own-currency loan, hedge plus debt sums to -1 and is nearly the same for every investor, i.e. the hedged debt spread over the currencies in proportion to the index's exposure.
- Trial (revertable): jinja2 added for pandas Styler; `art.table(..., style=...)` with `art.diverging` (Table 2) and `art.linked(src.fred_url)` (sources table). `art.table` now reloads every saved index level, and styled tables get a rule between groups of a multi-level index (CSS `:has`, one rule).
- Open (4): the summary table (legs, R² with interval and noise level) and what R² is measured on.
- Open (5): max-Sharpe variant and Sharpe reporting in step 7.
- Replaced: the investor-averaged weights and the own / beyond-shared table; they regressed converted returns and presented the resulting investor invariance and sum to one as findings, which are first-order algebra.
- Dropped: best-single-hedge rank; change in volatility (investor-specific; step 7).

### 5. Controls

- The measures the controls check follow step 4's summary table, still open.
- Negative: forwards shifted in time (several shifts); the measures should sit at their no-currency-link values with intervals covering them about 95% of the time. The notebook must compute this itself.
- Positive: 10y government bonds as par-bond monthly returns from yields; their hedges should match a pure quoting-currency hedge. The euro-area yield currently ends 2026-01, nine months before the others.
- Caveats at the bond section: yields are OECD monthly averages used as month-end values (smooths bond returns); the euro-area yield is an aggregate, not one bond.

### 6. Headline

- One table; one figure: bonds and stocks side by side as heatmaps of the step-4 summary (form open). Bonds should look like a pure quoting-currency hedge; stocks will not.
- Through `art`: a table is saved as CSV and shown by its own cell tagged `keep_output`, so nbstripout keeps the output; a figure is saved as PNG and included in markdown with a caption.

### 7. Walk-forward test

- Out of sample, rules estimated on a rolling 60-month window up to t-1 and applied in t, compared by realised volatility per investor × market and for the equal-weight portfolio: no hedge; denomination at 100%; denomination at 50%; denomination currency at its estimated ratio (right currency, right amount); all currencies at estimated positions.
- Optional variant: denomination plus the shared pattern, to test whether the all-currency edge comes from the pattern all indices share.

### 8. Conclusion and caveats

- Caveats that concern the whole study: no costs or fees; monthly rebalancing; one sample period. The others sit where the assumption is made (steps 3 and 5).
- Delete `handover/`.

## Later

- Stability over time: rolling own-currency position, 2002–2013 vs 2014–2025.
- Overnight rates (`IRSTCI01…M156N`) are complete on FRED for all six currencies 2002–2026, contrary to `handover/v2/forwards.md`; an alternative rate source if the 3M approximation is ever questioned.

## Dropped

- Persisted processed CSVs and `MANIFEST.csv`: the notebook recomputes from raw in seconds, and git dates the raw files.
- Longer history, realistic weights, the portfolio placebo (test D, low power), the best-single-hedge rank (test E).
- statsmodels and arch: the block bootstrap is a few lines of numpy and gives every interval the notebook reports.
- pytest and notebook asserts: the identities hold by construction and were checked once while building step 3. xlrd: the MSCI CSV is committed.
