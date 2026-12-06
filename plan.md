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
- Everything shown after a regression is real and could be applied mechanically as shown: hedges are currency exposures entered with forwards, and their return lines are what holding them earns (simple returns added each month, then compounded). The theoretical properties must still show exactly (e.g. variance removed by a fitted hedge equals its R²).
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

- `returns.py`: `UNHEDGED_STOCK_RETURNS` (investor × market), `FORWARD_RETURNS` (investor × short currency; monthly 1-month forward, linear P&L, zero at home), `DENOMINATION_HEDGE_RETURNS` (`expo.hedge_returns(expo.denomination_hedges(), FORWARD_RETURNS)`: the forward selling each market's quoting currency, per unit of the holding). `columns.py` gained `DENOMINATION`.
- No asserts: the home forward is zero by construction, and the "5 bp/month" agreement across investor currencies fails for forwards in about 70% of months.
- The 6×6 hedged-vs-unhedged plot is back (`plots.py`), now with the forward hedge; saved through `art.figure(..., save=...)`, shown by a markdown image cell with a caption below it.
- The forward-pricing caveats (3M rate for 1M forwards, no cross-currency basis, look-ahead from OECD monthly averages) sit at the forward section, stated as assumptions without numbers the notebook does not compute.
- Checked against `handover/v2/prep.py` on the same raw files: equal to 7e-16.

### 4. Risk-minimising currency hedges — in progress

- Done (1): why minimise risk. Posit zero expected forward return, so a hedge changes only risk and the best-Sharpe hedge is the least-volatile one; without the premise it would add a bet on expected returns. `FORWARD_MEAN_RETURNS` (Table 1): mean, standard error and t of the 15 forwards.
- Done (2): each investor's own hedge. `STOCK_HEDGES` (Table 2): OLS of the index return counted in investor currency c on the five forwards long c / short k; the hedge enters the opposite of the fitted combination, shown as currency exposure (positive buys, negative sells), rows sum to 0. The five forwards span every currency trade.
- Done (3): read from Table 2, no reference currency: within each index the rows nearly coincide except the investor's own currency, about one above the column (buying back the own currency for the holding's value); hedging by denomination would show -1 in the quoting currency's column and +1 in the own currency.
- Done: corollary on buying with borrowed money: a loan in any currency or basket equals an own-currency loan plus forwards the hedge buys back, so loan plus hedge is the same whatever the loan currency; with the own-currency loan, hedge plus debt sums to -1 and is nearly the same for every investor, i.e. the hedged debt spread over the currencies in proportion to the index's exposure.
- Trial (revertable): jinja2 added for pandas Styler; `art.table(..., style=...)` with `art.diverging` (Table 2) and `art.linked(src.fred_url)` (sources table). `art.table` now reloads every saved index level, and styled tables get a rule between groups of a multi-level index (CSS `:has`, one rule).
- Open (4): the summary table (legs, R² with interval and noise level) and what R² is measured on.
- Open (5): max-Sharpe variant and Sharpe reporting in step 7.
- Replaced: the investor-averaged weights and the own / beyond-shared table; they regressed converted returns and presented the resulting investor invariance and sum to one as findings, which are first-order algebra.
- Dropped: best-single-hedge rank; change in volatility (investor-specific; step 7).

### 5. Controls — done (tables); summary measures follow step 4 (4)

- Same calls and same output for all three tables: `ret.local_returns(PROCESSED_SOURCES, asset)` -> `ret.unhedged_returns(local, PROCESSED_SOURCES)` -> `expo.optimal_hedges(..., FORWARD_RETURNS)`, shown with `art.table(..., style=art.diverging)`. Only the local returns differ. Group names live in `columns.py`, FRED column labels in `sources.py`.
- Positive (Table 3): 10-year government par bonds priced from yields (`bonds` group in `PROCESSED_SOURCES`, `panels._bond_index`, yields aligned like the rates). Hedges sit close to a pure denomination hedge (mean deviation 0.06, max 0.20 at build time). Caveats at the bond section: OECD monthly averages interpolated to month-ends smooth bond returns; the euro-area yield is an aggregate.
- Negative (Table 4): each index's local return circularly shifted by half the sample (`ret.circularly_shifted`), converted into investor currencies after the shift, so the conversion stays in step. This is the study's null (local returns do not move with currencies), whose answer is the denomination hedge; deviations show the chance level (0.12 mean / 0.35 max at build time, against 0.35 / 0.99 for real stocks).
- Replaced: the shifted-forward control; its null (no relation at all, expected 0) also removed the currency conversion and so did not test the study's question.
- Open: intervals and the summary measure (R²) for all three tables, with step 4 (4).
- Open: both controls expect the denomination hedge, so none shows the method detects a known deviation from it. Proposed: the placebo's local returns plus a known exposure (beta times one currency's move against the quoting currency), through the same calls; the method should recover beta.

### 5b. Series least explained by currencies — done

- `least_explained.py` (cvxpy with Clarabel, scipy SLSQP and nnls): y is monthly log returns in USD summing to zero; with u = e^y the counted return u·g_c − 1 is linear in u, so variance and explained variance are quadratic forms u'N_c u, u'M_c u and R² = 0 is linear. `lex.least_volatile` and `lex.unexplained` (least volatile with R² = 0 everywhere; renamed from `unconstrained` on review, since it is the only problem with the R² condition) are convex in u (sum ln u ≥ 0) and solved by cvxpy to the global optimum. `lex.capped` (min max R² subject to max volatility ≤ cap) is non-convex: SLSQP locally from the least volatile series, constraints checked afterwards (SLSQP often reports 'Positive directional derivative' at already optimal points).
- Table 6 (`lex.summary`, `art.decimals(4)`): rows (series, measure) for R², volatility and volatility lower bound; columns the six currencies and `largest` (the bound only there, else N/A). Per-currency R² matches Table 7 (3e-13) and volatility `ret.annualised_volatility` of the counted returns (9e-15). In the capped series five currencies sit at the largest R² (EUR below) and the cap binds in three (JPY, GBP, CAD): the active constraints of a minimax optimum, matching the nonzero multipliers. `col.R2` names R² in every table.
- Guarantee: `lex.summary` gives the largest R², largest volatility and a lower bound on the volatility of any series with no higher largest R², an analytical inequality evaluated in floating point: Lagrangian weights λ, μ fitted by nnls to the optimality conditions, A = Σλ N + Σμ (M − τN), φ(u) = u'Au − ν Σ ln u, and with ℓ = λ_min(A) > 0 the strong-convexity bound φ(û) − ‖2Aû − ν/û‖²/(4ℓ) at the found series û (ν chosen for the smallest gradient); no solver involved, so the bound can no longer exceed the volatility (the earlier cvxpy-solved bound did by ~1e-8). The computed smallest eigenvalue is reduced by n·eps·|A| (6e-14 relative) so the curvature is not overstated; the text calls the bound an analytical inequality evaluated in floating point, not exact. A second external review's corrections were adopted (sample sd, s > 0, indefiniteness only for 0 < τ < 1, square root for units, λ normalisation stated, τ = 0 in reduced coordinates u = Qz, step 4 over the relaxed set with σ̄ > σ_min and 'strictly lower', not unique); its suggestion to use the cvxpy optimum as the τ = 0 bound was declined to keep that bound independent of the solver, and the daily-returns remark kept at the user's request. At τ = 0 the R² conditions are linear equations and the bound is taken on their solutions (scipy null_space), μ = 0. Bound = volatility (cap binding) also proves the capped R² optimal. At build time gaps 4e-11 (capped), 6e-10 (least volatile), 2e-7 (unexplained), frontier ≤ 4e-6. Text: main part (series, measures, problems) → '### Why the solutions are the best possible' (goal, roadmap, five steps each opening with why it is needed; step 2 adds uniqueness of both ends by averaging two solutions and the strict concavity of ln, which makes them the ends of the cap) → '### Results' (the cap, Tables 6–7, Figures 5–6); an external review found my earlier τ = 0 sentence wrong ('the μ terms vanish').
- R² certificate (step 4): the volatility bound evaluated at τ' < τ with the weights fitted at τ; if it exceeds the series' volatility, no series within that volatility has largest R² ≤ τ', so the best possible lies in (τ', τ]. Needs no exact equality (a review showed the earlier step-4 argument needed bound = cap exactly). The bound is not monotone in τ' (weights fit τ), so τ' is searched downwards from τ in steps of 10^(k/4). At build time: capped within 1.8e-11, frontier within 2e-9; least volatile only 0.9865 vs 0.9965 (a small fitted μ; uniqueness settles that end exactly); unexplained 0 trivially. Guards: positive anchor at τ = 0, positive Σλ. Text: s > 0 proven, zero-variance convention R²_c = 0, rank assumption, Sylvester and a non-convexity example, SLSQP introduced, margin called an estimate, cvxpy certifies / Clarabel solves.
- Proof scope (after repeated external reviews kept finding new qualifications): only claims the conclusion uses stay, each argued or cited (Boyd and Vandenberghe §9.1.2 for the strong-convexity bound); cut rather than qualified: uniqueness of the ends, s > 0, the non-convexity proof, the zero-variance convention (replaced by defining 'explained at most τ' as u'(M − τN)u ≤ 0), the old exact-equality step. The R² certificate compares with the cap passed in (`caps=`); the least volatile series has none (N/A). Heading: 'What the solutions guarantee, and why'. Step 4 requires the bound to exceed the cap by a relative 1e-10 (rounding margin; intervals 5.6e-11 capped, ≤ 1.8e-9 frontier) and states τ' < τ* ≤ τ. Speed: the convex solves give each currency's mean its own variable (sparse instead of a dense term in every norm), 0.1 s instead of ~9 s each; `art.figure` saves without `bbox_inches='tight'` (2.4 s per 36-panel figure; images lose a 9-pixel margin); the notebook runs in ~85 s instead of ~120 s, with SLSQP (capped and frontier) the remaining main cost. Table 6 has a column 'bound' (explained in the caption; a longer name made the column wide, and a newline in it does not wrap in HTML but leaks into the CSV) instead of two mostly empty bound rows. Stable kept outputs: `art.table` gives each styled table an id from its content (the Styler's id is random) and stores the table as plain text instead of the Styler's repr (a memory address); the committed notebook is byte-identical across runs. API checked against the proof: each solver returns a `lex.Solution` (series plus the certificate its problem needs); `summary` only measures and lays out; `frontier(lowest, highest, ...)` takes the two ends; the capped series is re-centred to an exact zero sum and certified against the cap it actually meets (rounding put it 7e-15 above); R² is 0 at zero variance as in step 1; the module docstring and certificate functions refer to the proof's steps. Problem statement and proof live in `notebooks/texts/least_explained_{problem,proof}.md` (git is the control; an AGENTS.md protection rule was tried and reverted as too specific), shown by `art.text(...)` cells tagged keep_output; cleaned of table and figure numbers, function names, the fixed margin and counts tied to the data; solvers named as 'a convex solver (e.g. cvxpy with Clarabel)'. nbdime was tried and removed (not useful enough); notebook diffs stay with nbstripout's textconv. Purpose review applied: one certificate per series as its problem needs (capped: R² bound within the cap; least volatile: volatility bound over all series, fitted without R² weights, which fixed a gap where its bound covered only series explained no more; unexplained: volatility bound over the R² = 0 solutions); uniqueness of the least volatile series restored because the frontier's left end needs the lowest R² at the lowest volatility; convexity of the ends, the non-monotonicity explanation and the scope sentences left the proof (scope moved to the main text); Figure 5 crosses show each point's own certificate. Test for every part of the proof and every review point: is it needed to show that no series is much better than the constructed ones? Needed parts must be correct; anything else is cut, whether or not it is true.
- Frontier (`lex.frontier`, Figure 5, `viz.frontier`): capped series at 6 caps spaced evenly on a log scale between the ends, with the three series marked and the bounds as crosses. Cap: stocks' average annualised volatility of simple local returns (14.75%), worst-case R² 0.153. Section runs in about 90 s.
- Tried and dropped: semidefinite relaxation (Clarabel needed 13 GB), convex-concave procedure (correct, 767 s), SLSQP in u variables (diverged); minimum Σy² as the R² = 0 selection (2800% volatility); multi-start seeds (replaced by the bound).
- History: the construction first used simple y (−100% loophole), then log y on log forwards (R² disagreed with the hedge tables), then simple-return R² solved fully by SLSQP; now the convex/bound design above.
- `art.table` writes and shows -0.0 (left by rounding tiny negatives) as 0.0; the figure titles do the same.
- Figures 1–5 share `viz.hedged_vs_unhedged(unhedged, hedge, title)`: growth of one unit Unhedged, Hedged (monthly sum of unhedged and hedge return, compounded) and Hedged / unhedged (their ratio, so its distance from one on the log axis is the gap between the other two), one y scale shared by all panels of a figure (user: no differing y scales inside a plot), labelled only at powers of ten (at most two labelled decades, unlabelled minor ticks at 2–9); Figures 1–4 on one log scale per figure, Figure 5 with `scale_per_column=True` (one log scale per series, approved by the user; a compressed asinh(ln growth) axis was tried and found hard to read), each panel titled with the variance removed, 1 − var(Hedged)/var(Unhedged) of monthly returns; each figure titled with its series and hedge. A compounded hedge-alone line was dropped: exactly, hedged/unhedged = Π(1 + h/(1+u)) while the hedge alone is Π(1 + h); since the hedge moves against the holding, its losses fall in months the holding rose and count for less, its gains in months it fell and count for more. In logs the difference is ≈ −Σ h·u (within 0.01), and for a regression hedge cov(h, u) = −var(h) exactly, so it is ≈ (T−1)·R²·var(u), the variance the hedge removes summed over the months (within 0.02 on all stock panels; JPY/CA 0.75). The earlier symlog axis compressed the stock paths above 1 (33 of 36 panels end there). Every hedge table carries an uncoloured R² column (`art.diverging(col.CURRENCIES)` colours only the currencies, empty cells show N/A); for fitted hedges it equals the variance removed by holding the hedge (checked to 2e-16), for the denomination hedge it is empty (set by rule, not fitted). Every hedge is a table of currency exposures (`expo.optimal_hedges`, `expo.denomination_hedges`) and earns `expo.hedge_returns(hedges, FORWARD_RETURNS)`. Unified design, one hedge table then one figure per application: Table 1 / Figure 1 denomination hedge on stocks, Table 3 / Figure 2 stocks, Table 4 / Figure 3 bonds, Table 5 / Figure 4 shifted stocks, Table 7 / Figure 5 constructed series (`expo.optimal_hedges(lex.counted(...))`); Table 2 is the forward mean returns, Table 6 the least-explained profile. Adding Table 1 renumbered every later table by one. For fitted hedges the variance removed equals the regression R² (checked to 1e-16). At build time: Figure 1 −0.67..0.60 (the denomination hedge adds risk in some panels); own-currency diagonal stocks 0.24–0.41, bonds 0.01–0.11, shifted 0.01–0.03; constructed capped 0.16–0.19, unexplained 0.003–0.004, least volatile 0.997–1.000 (Table 6 measures the construction in log returns instead).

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
