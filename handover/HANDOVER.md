# Handover: currency-hedging study

## Purpose

The research question: **does hedging stock indices by their quoting (denomination) currency
improve anything systematically, or does it only look good because of the particular FX path in the sample?**

How to frame it (please keep to this framing; it is easy to slip out of):

- The currency an asset is *counted* in is bookkeeping. It is a unit, like cm vs feet, and converting it
  changes nothing you own.
- A hedge is a real position: a 1-month forward, **short x / long c**, sized to the holding. Only that
  position changes final wealth.
- So "hedging by denomination" means adding one particular set of forward positions. It has value only
  if the asset's value really co-moves with x. Whether it does is an empirical property of the asset,
  not of the quote currency.
- Invariance identity: if the last step hedges into c and you measure against c's cash rate, the excess
  return comes out (to first order) the same for every c, *whatever* was done before. Seeing that
  invariance only confirms the last step. It does not validate the hedge itself, and it does not mean
  the result says anything about "local returns".

## Current state

- `hedging.ipynb`: the original notebook. It loads MSCI and FRED data, builds a return table
  (hedged/unhedged × investor currency × market), and computes Sharpe ratios. It was never finished.
- `prep.py`, `analysis.py`: reference scripts from the review session. Run them with
  `python analysis.py stocks|bonds`.
  - `prep.load` reproduces the notebook's cleaned data exactly.
  - `analysis.py` implements tests A–F for stocks and bonds.
  - Reuse the logic; do not treat them as polished code.
- `results.txt`, `results_bonds.txt`: outputs with the corrected forward formula, to use as a
  regression baseline. Any older copies used a wrong second-order forward term; ignore them.

### Changes to the notebook's method

1. **Portfolio: replace `prod(levels) ** (1/6)` with the mean of the monthly simple returns
   (monthly rebalanced).**
   - The geometric mean of levels is *not* the continuously rebalanced portfolio. For a continuously
     rebalanced portfolio, d ln V = Σ wᵢ d ln Sᵢ + ½(Σ wᵢσᵢ² − σ_p²) dt. The geometric mean keeps only
     the first term and loses the rebalancing (diversification) return.
   - In this data the predicted gap is 0.31%/yr. The measured gap, monthly-rebalanced vs geometric
     mean, is 0.33%/yr (USD base: 8.32% vs 7.99% CAGR). So monthly rebalancing already gets you close
     to continuous rebalancing; how often you rebalance is not the issue.
2. **Hedge: replace the two-step product (local value × cash_c/cash_x) with monthly forwards.**
   - P&L per unit of notional = `cash_c_growth / cash_x_growth − (c-per-x growth)`.
     The hedged return is `R + f`.
   - The product form is a quanto. A continuously rolled forward hedge differs from it by
     cov(local return, FX).
   - Here the two agree within about 0.02%/yr (USD base: 8.36% vs 8.34%). So the old notebook's hedged
     numbers were fine. The change is for consistency with the portfolio fix and with a hedge you can
     actually trade.
3. `test()` divides by `len(DC)` where it should divide by `len(DS)`. Both are 6, so the bug is latent.
4. The Sharpe ratio mixes the risk effect with the FX drift of this one sample. Report them separately:
   test A shows Sharpe with the forwards' average return set to zero.
5. Debug leftovers to remove: the `XXX` cell, the empty Utils section, and the title typo ("Heding").
6. Paths: keep the one-place constants (`ROOT_DIR`, `DATA_DIR`, …).
   - In the notebook, a CWD-relative root is fine.
   - In `src/` modules, derive the root from `Path(__file__).resolve().parents[2]` and import it into
     the notebook, so the two can't diverge.

### Findings so far (2002-05 to 2025-10, monthly)

- **Stocks**, risk-minimising forward positions estimated per index:
  - US stocks load about 0.1 on USD and Japanese stocks about 0.0 on JPY.
  - Eurozone (about 0.85 on EUR), Swiss (about 0.5 on CHF), UK and Canadian stocks load partially on
    their own currency.
  - On top of that, every index shares the same pattern: short CAD, short GBP, long JPY/USD.
  - The quoting currency is the best single hedge for an index in only 6 of 36 cases.
- **Bonds** (positive control, 10y government bonds): own-currency position 0.89–1.11
  (t = 14–49), others mostly 0–0.3. The quoting currency is the best single hedge in 36 of 36 cases.
  Hedging lowers volatility by 35–50% for every investor currency.
- **Whether hedging stocks lowers risk depends on the investor's currency**, through how that currency
  moves with world equities:
  - lower volatility for CHF, USD and JPY investors (bootstrap probability 100%);
  - neutral for EUR and GBP investors;
  - higher volatility for CAD investors.
- Sharpe: the only significant gain is for a CHF investor (0.40 → 0.53). Most of it is the franc's
  appreciation; with the forwards' average return set to zero, Sharpe is 0.46.
- The portfolio-level placebo (test D) has **low power**: bonds rank only at about the 16th percentile
  despite a real effect, because at portfolio level only the total hedged per currency counts.
  Do not use D as evidence. Tests E and F are the ones that discriminate.

## Target repo layout (managed with uv)

```
pyproject.toml, uv.lock          # uv init --package; uv add ...
data/
  raw/fred/<SERIES_ID>.csv       # auto-downloaded
  raw/msci/<export file>         # manual download, committed
  raw/MANIFEST.csv               # series id, source URL, download timestamp
  processed/*.csv
results/
  tables/*.csv
  figures/*.png
src/hedging/
  paths.py      # ROOT_DIR etc. via __file__
  fetch.py      # downloads + manifest
  prep.py       # cleaning, monthly return blocks
  analysis.py   # regressions, bootstrap, rolling windows, walk-forward
notebooks/hedging.ipynb          # narrative; imports hedging.*; tables and plots
tests/test_identities.py         # pytest sanity checks
```

uv setup:

- Runtime dependencies via `uv add`: pandas, numpy, matplotlib, statsmodels, arch, xlrd.
- Dev dependencies via `uv add --dev`: pytest, ipykernel.
- Run tests with `uv run pytest`.
- In VS Code, select `.venv` as the notebook kernel. The project installs editable, so
  `import hedging` works in the notebook.

The user prefers **little custom code and standard, supported tools**. Concretely:

- Use statsmodels `OLS(...).fit(cov_type='HAC', cov_kwds={'maxlags': 6})` instead of the hand-written
  Newey-West in `analysis.py`.
- Use `arch.bootstrap.CircularBlockBootstrap` (or `StationaryBootstrap`) instead of the hand-written
  block bootstrap.
- Use plain pandas for FRED downloads. No API key is needed and no `pandas-datareader`.
- No new frameworks or class hierarchies.

## Tasks

### 1. Automatic data loading and saving

- `fetch.py` downloads every FRED series to `data/raw/fred/<id>.csv` via
  `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>`
  (`pd.read_csv(url, index_col=0, parse_dates=True, na_values='.')`).
  - Skip series that already exist unless `refresh=True`.
  - Append source and timestamp to `MANIFEST.csv`. FRED revises data, so the vintage matters.
  - Commit the raw files; they are small, and committing them makes results reproducible.
- Series:
  - 3M rates: `IR3TIB01{US,EZ,JP,GB,CA,CH}M156N`
  - 10y yields: `IRLTLT01{US,EZ,JP,GB,CA,CH}M156N`
  - FX: `DEXUSEU, DEXJPUS, DEXUSUK, DEXCAUS, DEXSZUS`
    (EUR and GBP are quoted as USD per unit; invert them so every rate is currency per USD)
- MSCI stays manual (MSCI end-of-day index data search, gross returns, USD, monthly). Six indices:
  USA, EMU, Japan, United Kingdom, Canada, Switzerland (Standard, Large+Mid Cap).
  - Write the exact download steps in the README.
  - Try reading the `.xls` export directly (via `xlrd`) so the manual CSV conversion step goes away.
    MSCI exports are sometimes HTML or have header rows, so verify the format. If it isn't clean,
    keep the manual CSV step and document it.
- Loaders fail with a clear message when a raw file is missing.

### 2. Persist processed tables as CSV (long/tidy format; avoids multi-index CSV headers)

- `processed/monthly_inputs.csv`: date, series, value
  (stock levels in USD, cash total-return indices, FX in currency per USD, bond local returns)
- `processed/returns.csv`: date, asset_class, market, base_ccy, hedge (`none` / `denom` / `<ccy>`),
  return, excess_return
- `processed/forwards.csv`: date, base_ccy, short_ccy, return
- `results/tables/*.csv`: one per test below
- Each stage reads the previous stage's CSV, so the notebook can start from the processed files.

### 3. The comparative test: is there a currency component? (the core deliverable)

Run the same pipeline for every asset class:

- **Stocks:** the 6 MSCI indices (the test subject).
- **Positive control:** 10y government bonds. Build par-bond monthly returns from the yields
  (see `prep.bond_levels_usd`): buy at last month's yield, reprice one month later at this month's
  yield with 10y − 1/12 maturity, plus 1/12 coupon.
- **Negative control:** circularly shift the forward returns in time (e.g. by 24, 36 and 48 months)
  and rerun the regressions. This keeps every series' own behaviour but breaks the timing, so it gives
  the null distribution of the own-currency position (expected about 0, for stocks and bonds alike).
  - Do *not* use "mislabelled currency" as a negative control. The off-diagonal positions are not
    expected to be 0 for stocks, because of the common CAD/JPY/USD pattern.

For each asset, index and investor currency c, regress the index's monthly return counted in c on the
five forwards (short x / long c), with HAC standard errors. Skip the home market: when x = c there is
no forward. Then report:

- the own-currency risk-minimising position and its 95% CI;
- the own-currency position *beyond* the pattern shared by all indices: the own-currency coefficient
  minus the average coefficient on that currency for the other indices of the same asset class;
- the rank of the own currency as the single best hedge (test E);
- the volatility change from the denomination hedge (index and portfolio), with a block-bootstrap CI.

Headline output:

- **One table:** rows = asset class × index, columns = own-currency position, CI, the position beyond
  the common pattern, best-hedge rank, Δvol.
- **One figure:** two heatmaps side by side (bonds | stocks) of the position matrix,
  indices × currencies, for base CHF. Bonds should show an identity diagonal; stocks will not.

Acceptance:

- Bonds: own-currency position within about 0.8–1.2 and far from 0.
  (A strict "does not reject 1" check is too tight: UK 0.89 ± 0.06.)
- Negative control: positions centred on 0, with CIs covering 0 in about 95% of shifts.
- Stocks are reported as measured.

### 4. Things the user had not listed

1. **Walk-forward test.** The regressions are in-sample. Estimate the risk-minimising positions on a
   rolling 60-month window using data up to t−1 only, apply them in month t, and compare out-of-sample
   volatility against *no hedge*, *full denomination hedge* and *50% hedge*. This is the honest test of
   whether any hedging rule improves things.
2. **Stability over time.** Plot the own-currency position on rolling 60-month windows, and report
   2002–2013 vs 2014–2025.
3. **Longer history (optional).** The sample starts in 2002 because the JPY 3M series starts in 2002.
   Check FRED for substitute short rates (e.g. Japanese call or immediate rates, German 3M rates and DEM
   for pre-1999 EUR) to extend back towards the 1970s–80s, for an independent check against Campbell,
   Serfaty-de Medeiros & Viceira (2010), which covers 1975–2005.
4. **Realistic weights.** Equal weight is not what a world index investor holds. Add a variant with
   fixed weights (a parameter, e.g. roughly MSCI World country weights).
5. **Investor view.** Report everything for a CHF investor first, because that is the user's currency.
   Include hedge ratios of 0, 50 and 100%.
6. **Sanity tests in pytest** (`tests/test_identities.py`):
   - the denomination-hedged home market equals the unhedged home market exactly (the forward is 0);
   - hedged excess return agrees across investor currencies within a small tolerance (e.g. 5 bp/month).
     It is only exact to first order with discrete monthly forwards.
   - One-off during migration, not a permanent test: check that `prep.load` reproduces the old
     notebook's Sharpe numbers (e.g. base USD, Japan: 0.09804 unhedged, 0.13517 hedged with the old
     product hedge). Then drop the old method.
7. **Caveats to state in the notebook:**
   - forwards are approximated with interbank rates (the cross-currency basis is ignored);
   - no transaction costs or fund fees;
   - monthly rebalancing;
   - one sample period;
   - OECD rates and yields are monthly averages dated the 1st and are used as month-end values, which
     smooths bond returns and misaligns cash returns by up to about half a month;
   - the euro-area yield is an aggregate, not one bond.

## Out of scope

Tax treatment, specific products or ETFs, live forward quotes.
