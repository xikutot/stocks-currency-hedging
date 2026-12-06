# Cleanup plan

## Progress

Updated after each batch; if work stops, it resumes from the first batch not marked done.

- Plan final (your report: R8 dropped, `returns.py:64` gone, D3 precedence unknown; R12 reworked, R13 added).
- Batch 0 done: `handover/` removed; docstrings (`_capped` with the solver reasons from S1, `_quadratic`, `_quadratic_gradient`, `_volatility`); walk-forward helpers private; `__future__` import dropped; history comments reworded; `zip(strict=...)` everywhere (`strict=False` where colours or an empty `mu` deliberately differ in length), `l` -> `weight`, nested `max` flattened, `[tool.ruff] line-length = 120`. All 10 tables identical (recomputed). Left: Ruff PLR0917 on `_bound` (six positional arguments from `_fit`), not in the plan.
- Batch 1 done: `src/hedging/commands.py` with `run-notebook [--strict]`, `preview-notebook-commit`, `check-types`; `[project.scripts]`; dev: nbclient, nbqa, pyright==1.1.414, pandas-stubs==3.0.5.260730; `[tool.pyright]`. nbstripout reads `extrakeys` from git config itself, so the preview calls it plainly. Verified: `run-notebook --strict` clean (112 s), no table or figure differs from HEAD, preview equals HEAD's notebook, `check-types` reports the expected 21 errors and the notebook's 1 warning.
- Batch 2 done: `ret.monthly_growth` public (U2); `_worst_r2` gone (U3); one row builder `_rows` (S3); one `hedge_returns` for fixed and monthly positions (S4); one comparison loop `_compare` (S5); frontier starts from `lowest.series` (S7); `art.table(index=)` dropped (S8); `artifacts.py` public API first (S9); `lex.counted` now delegates to `ret.unhedged_returns(..., quoting="USD")` with `lex._BASE` (K3, kept as a thin conversion from solutions); two new Ruff findings fixed. Verified: all 10 tables identical in process; `run-notebook --strict` clean (108 s); no table or figure differs from HEAD; committed form unchanged.
- Batch 3 done: `plots.py` split into `_view_*` (data for a figure, with S1's note on Hedged / unhedged) and `_draw_*` (matplotlib) behind the same three public functions (S6 option b); one `_label_powers_of_ten` for both log axes; `col.VOLATILITY_BOUND` now internal to the frontier view; parameters `points`, `sets` (N5); three plots type errors fixed in passing. Verified: all 9 figures pixel-identical, rendered in process as the notebook does.
- Batch 4 done: type errors 21 -> 1 (the remaining one, the threaded holding-level name, goes with N3). `art.table` takes DataFrames only (every call does), `_GROUP_RULE` typed `CSSDict`, subsets as `pd.Index`, `read_fred` selects its column by name, `np.geomspace` with explicit ends, growth dict keyed by currency, `sum(..., zero)` in `_bound`, `_quadratic` returns `float`, two `cast`s for cvxpy typing with their reason, panel titles formatted in the growth view. Verified: 9 figures pixel-identical, 10 tables identical.
- Batch 5 done: `expo.risk_minimising_hedges` (N1); `STOCK_DENOMINATION_HEDGES` / `_RETURNS`, files `stock_denomination_hedges.csv`, `stock_denomination_hedged_vs_unhedged.png`, old files removed (N2); level `col.HOLDING = "holding"` everywhere, no threading (N3); `lex.largest_measures` (N4); `art.table(..., decimals=n)` rounds and formats, `art.decimals` gone, `diverging` only colours (U1), Tables 2/9/10 now styled with two decimals (U4); `ESTIMATION_WINDOW` (M3). Verified: `run-notebook --strict` clean (81 s); all figures pixel-identical (Figure 1 under its new name); each changed CSV differs only in its header line; kept outputs changed only for the hedge tables (header and content id, HTML otherwise equal) and Tables 2/9/10 (styled); `check-types` 0 errors, notebook 1 warning (R9).
- Batch 6 done: one `src.FRED_SOURCES` table (kind, name; FRED series, contents) for all 23 series, with the commodity selection reasons as a comment; `fetch_fred` and `panels` read it (K1; the commodities' quoting currency stays in `col.DENOMINATION`, so N6 is not done); `data/processed/month_end_sources.csv` via `art.dataset`, read-back instructions in Processed sources (S11); kept lines `Sample: 2002-04-30 to 2025-12-31, 285 month-ends` (R12) and `Volatility cap: 0.1475` (R9) via `art.value`; `notebooks/texts/least_explained.md` merged with both subheadings and an introducing sentence (R5); the four sets defined at the end of Controls (R7). Verified: panel identical to the bit; dataset reads back to the bit and is not rewritten when unchanged; merged text equals the two originals plus headings; no table or figure changed; `check-types` 0 errors, 0 warnings.
- Batch 7 done: title "Should the quoting currency decide how a stock index is hedged?" in notebook, README and `pyproject.toml` (M2); "## Contents" outline after the introduction, checked against the headings and captions by script (R13); Table 2 read (R1); denomination hedge defined as the position (R2); controls intro (R3); "Stock returns shifted in time", prose "shifted stock returns" (R4); Table 8 caption says the method finds Table 7's R² (R6, checked: 2e-13); verdict restatements dropped from the two readings (R10); "same cost" weakened in the reading and the conclusion (R11); S1 destinations: overnight-rates clause in the forward caveats (checked on FRED: all six complete over the sample), stability over time in Further research, `savefig` comment; README Commands section and dataset line (M1). Verified: notebook ran, no errors or stderr, all 118 cells executed; no table or figure changed; `check-types` and Ruff clean.
- Batch 8 done: `agent/STYLE.md` with the project's conventions (C1). Not done, by the plan's own conditions: K2 (`exposure.py` is 180 lines after S3–S5), N6 (needs K1's quoting column, skipped), R8 (dropped). Waiting for you: the AGENTS.md proposal below, and the final commit deleting `plan.md` and `cleanup.md`.
- Final check of every item: 41 items verified by script against the files; R2 checked by reading all 48 uses of "denomination hedge" (each means the position); S3 was incomplete (`denomination_hedges` built its own index), now fixed: one `_rows(holdings)` and one `_holdings(unhedged)`; Tables 1, 3–6, 8–10 recomputed identical, `check-types` 0 errors, Ruff clean. Not done by the plan's conditions: K2, N6 (and so L1's move; the comment stays at the mapping it explains), R8 (dropped). Left to you: the Problems panel in your editor (I1), the preview against the staged notebook after you stage (D2), the AGENTS.md proposal, the final commit.

Goal: leave the repository as a reader would want to find it: a notebook whose path from raw data to the
conclusion has no detours or stale words, a package with one home per idea, and documents that state the
current truth. No result may change unless an item says so.

Every item names the AGENTS.md bullet it serves, where it applies (file and line or notebook cell), what
to do concretely, and how to verify it. **A** marks items that change what a reader sees or a name, so
you can look at them when you check the result; **decided** marks your decisions. The research the first
drafts deferred is done; its findings are in the items, marked **found**.

**Priorities:**
- **P1:** wrong, stale or misleading today. Do first.
- **P2:** simplifies or clarifies noticeably. Should do.
- **P3:** polish. Do if cheap, or drop.

Cell numbers refer to the notebook as of this plan (114 cells; Conclusion at 108).

`plan.md` and this file are deleted in the final commit (S1).


## AGENTS.md proposal (verbatim, not applied)

Three changed lines, no new bullet: AGENTS.md stays as long as it is, and `agent/proof.py`'s fixed key
list needs no change.

**1. Point to the style guide** (introduction, a sentence added at its end; not a bullet, so it costs
no review line):

> Before: This file is not a map of the current implementation; it describes how an agent should work in this repo. The work here is to produce a notebook that proves whether or not the denomination currency of stocks should be used for a hedging decision.
>
> After: This file is not a map of the current implementation; it describes how an agent should work in this repo. The work here is to produce a notebook that proves whether or not the denomination currency of stocks should be used for a hedging decision. Conventions specific to this project live in `agent/STYLE.md`.

**2. Magic strings** (Concern: a literal that carries meaning is knowledge, so it belongs under the
same rule):

> Before: - Concern: Give each kind of knowledge one named home; extract only when one sentence without "and" describes it.
>
> After: - Concern: Give each kind of knowledge one named home, including any literal that carries meaning or repeats; extract only when one sentence without "and" describes it.

**3. Claims to readers** (Verify: today it checks what changes mean; this extends it to what the
deliverable tells its readers, which *Reporting* doesn't cover, since that governs claims made to you):

> Before: - Verify: Check what changed means rather than whether checks pass; confirm outputs semantically, reproduce failures where they occur; prefer that evidence over clean checks, assumed equivalence, or line, file, and diff counts; clean checks prove correctness, not clarity or equivalence.
>
> After: - Verify: Check what changed means rather than whether checks pass; confirm outputs semantically, reproduce failures where they occur; prefer that evidence over clean checks, assumed equivalence, or line, file, and diff counts; clean checks prove correctness, not clarity or equivalence. A result the deliverable states to its readers must follow from what it computes, checked against the numbers when written.

**Optional, a typo** (Path): "the reader's path from raw data to a the final poof" → "the reader's
path from raw data to the final proof".

---

## 1. Reader: path (raw data → conclusion)

**R1 · P1 · A · Read Table 2 before relying on it.**
- *Where:* cell 26 posits zero expected forward returns and points to Table 2 (cell 28/29), but nothing reads the table.
- *Why:* the premise behind the whole risk-minimising criterion is left for the reader to judge alone.
- *Found:* fourteen of the fifteen |t| are below 1.6; JPY/CHF is at 2.1.
- *What:* one paragraph after the Table 2 caption: "The means are about as large as their standard errors, so the sample can neither confirm nor reject the premise; one of the fifteen lies beyond two standard errors, about what fifteen pairs give by chance."

**R2 · P1 · A · "Denomination hedge" defined twice, differently.**
- *Where:* cell 16, "Denomination hedge: the unhedged return plus the forward that shorts…", defines a *return*. Everywhere else (Table 1, Figures 1/8/9, conclusion) the denomination hedge is the *position*.
- *What:* reword the bullet as "**Denomination hedge**: the forward that sells the index's quoting currency against *c*, sized to the holding; the hedged return is the unhedged return plus the forward's. For the home market (*x* = *c*) the hedge is empty."
- *Verify:* grep the markdown for "denomination hedge" (43 uses) and check that each refers to the position.

**R3 · P2 · A · The controls intro promises a known answer that the commodities don't have.**
- *Where:* cell 41: "The method has to give the known answer where there is one. The three controls below…".
- *What:* "Two controls have a known answer: government bonds, and the stock returns shifted in time. The commodities have none, but they share one quoting currency, so they show whether that currency alone sets the hedge. All three use the same calls and produce the same table as Table 3."

**R4 · P2 · A · One name for the shifted set.**
- *Current names:*
  - heading "### Local returns shifted in time" (cell 51);
  - label "Shifted stocks" (figures, Tables 9/10);
  - "stock returns shifted in time" (opening, conclusion);
  - "shifted stocks" (4×).
- *What:* heading "### Stock returns shifted in time"; label "Shifted stocks" in tables and figures; prose "the shifted stock returns". Then grep for the leftovers.

**R5 · P2 · A · decided · One text for the least-explained problem and its proof, introduced in the notebook.**
- *Why:* the split into `least_explained_problem.md` and `least_explained_proof.md` exists only because the notebook wanted a heading cell between them (cell 71). Problem and proof are one argument.
- *What:*
  1. Merge them into `notebooks/texts/least_explained.md`, with the two subheadings inside the text (`### The problem`, `### What the solutions guarantee, and why`). One `art.text` cell replaces cells 70–72.
  2. One sentence before the text, not touching its content: "This chapter builds the floor used in the conclusion: the least that currencies can explain of any series of a given volatility. The Frontier section then places every series of the earlier chapters against it."
  3. Update the `least_explained.py` module docstring, which names both files.
- *Found:* VS Code's notebook outline is built from Markdown *cells* (its filters cover Markdown headers, code cells and code-cell symbols); I found nothing that reads headings inside outputs. Expect the two subheadings to render as headings but not to appear in the outline, which you said is fine. A glance in your editor after the change confirms it.
- *Verify:* the merged file is the two files concatenated plus the two headings: diff against the originals, with no other change.

**R6 · decided · Table 8 and Figure 6 stay.** They apply the method to the constructed series and so reassure the reader that neither the series nor the method is pathological. *Optional (P3, A):* say that in one sentence in Table 8's caption, since today the notebook doesn't say why they're there.

**R7 · P2 · Define the four sets where they are complete.**
- *Where:* `UNHEDGED_SETS` is defined in the Frontier cell (85) but used by Comparison (92) and Out of sample (101).
- *What:* move it to a code cell at the end of Controls, after Commodities, where all four sets exist.

**R8 · dropped.** You tested it: links to headings don't work in your editor. The conclusion keeps plain chapter names.

**R9 · P2 · A · decided · Show the volatility cap in its own kept cell.**
- *Where:* cell 75 ends with a bare `VOLATILITY_CAP`, whose output isn't kept, so the committed notebook never shows the cap that Table 7 and the frontier are read against.
- *What:*
  - a dedicated `keep_output` cell printing one labelled line, e.g. "Volatility cap (the stock indices' average annualised volatility): 0.1475";
  - the line comes from a small `art.value(label, number, decimals=4)`, so the cell stays one simple call;
  - the computing cell loses its bare expression.
- *Verify:* the kept output is plain text and stable across runs.

**R10 · P3 · Reduce the verdict repetition.**
- *Where:* the last sentences of the Comparison reading (98) and the Out of sample reading (107) restate the conclusion almost word for word ("the quoting currency is the right hedge for government bonds but not for stock indices").
- *What:* keep it in the opening and the conclusion; in the two readings, end with what each section adds ("…within the sample" / "…decided from past data only") and drop the restatement.

**R11 · P1 · A · found · Weaken the claim that stocks bear the same cost of estimating.**
- *Where:*
  - the Out of sample reading (107): "although their estimated hedges bear the same cost";
  - the conclusion (109): "although estimating costs as much there as the shifted stock returns show".
- *Found:* from in-sample to out of sample, the risk-minimising hedge's median share of variance removed falls by 0.04 for stocks and by 0.12 for the shifted stock returns. The stocks bear *a* cost of estimating, measurably not the same one, and the notebook doesn't compute the stocks' own cost.
- *What:* "although estimating has a cost, as the shifted stock returns show" in both places.

**R12 · P2 · A · decided · Show the sample's first and last month-end in a kept line.**
- *Where:* Processed sources (cells 12–14). The panel's table stays a debug view, not kept, as it should be.
- *What:* one `keep_output` cell, `art.value("Sample", pan.sample_period(PROCESSED_SOURCES))`, printing e.g. "Sample: 2002-04-30 to 2025-12-31, 285 month-ends". It's computed, so a data refresh can't make it stale. `art.value` is the same helper as R9's.

**R13 · P2 · A · decided · An outline after the introduction.**
- *What:* "## Contents" right after the opening text, a nested list of the chapters and sections with one line each on what they show. Readers then see the structure before reading, and can go to the conclusion first.
- Plain text, no links, since links to headings don't work in your editor (R8).
- *Verify:* the outline matches the headings, by script.

---

## 2. Reader: first read (names carry the meaning)

**N1 · P1 · A · `expo.optimal_hedges` → `expo.risk_minimising_hedges`.**
- *Why:* the text says "risk-minimising hedge" 21 times and "optimal" never.
- *Where:* 5 notebook calls; `exposure.py` (definition and one internal use).
- *Verify:* notebook outputs byte-identical.

**N2 · P2 · A · Stock-only names that look general.**
- `DENOMINATION_HEDGES` / `DENOMINATION_HEDGE_RETURNS` (cell 18) hold the stock indices' hedges only.
  - Rename to `STOCK_DENOMINATION_HEDGES` / `STOCK_DENOMINATION_HEDGE_RETURNS`.
- Figure 1 is saved as `hedged_vs_unhedged.png`, but Figure 2 as `stock_hedged_vs_unhedged.png`.
  - Rename to `stock_denomination_hedged_vs_unhedged.png` and `stock_denomination_hedges.csv`.
- *Verify:* the image cells point to the new files, and git shows renames with identical content.

**N3 · P2 · A · decided · One name for the holding level: "holding".**
- *Today:* the second level is "market" for stocks, bonds and commodities and "series" for the constructed series; code threads `unhedged.columns.names[1]` / `index.names[…]` through 5 places in `exposure.py` (lines 39, 72, 87, 147, 198).
- *What:* `col.HOLDING = "holding"` names the level wherever it is built (`ret.unhedged_returns`, `expo.denomination_hedges`, the walk-forward; `lex.counted`, unless K3 removes it); the five threading sites use the constant; table headers read "holding".
- *Verify:* every table CSV changes only in its header ("market"/"series" → "holding").

**N4 · P2 · A · `lex.largest` → `lex.largest_measures`.** "largest" alone doesn't say *of what*: it returns the largest R² and largest volatility over investors.

**N5 · P3 · Parameter names in `plots.frontier`.** `frontier(frontier, summary, others, title)`: the first parameter shadows the function name, and `others` is what the comparison calls `sets`. Rename to `frontier(points, summary, sets, title)`; folded into S6.

**N6 · P3 · A · `columns.py` holds more than column names.** Only together with K1, which can move the commodities' quoting currency into the sources table; otherwise leave it.

---

## 3. Code: reuse (the stack's own mechanism)

**U1 · P2 · A · Rounding belongs to the table, not the notebook.**
- *Where:* ten output cells call `art.table(X.round(2), …)` or `.round(4)`, while the styles repeat the precision for display.
- *What:* `art.table(…, decimals=2)` rounds before saving (with `_without_negative_zero`) and formats the display. The `.round(n)` calls go, `art.decimals` disappears, and `diverging` stops formatting.
- *Verify:* every CSV byte-identical; the HTML shows the same digits.

**U2 · P2 · One home for "monthly growth of the sources".**
- `returns._growth(sources)` and `least_explained._growth(sources)` compute the same ratio.
- *What:* a public `ret.monthly_growth(sources)`, used by both.
- *Verify:* Table 7, the frontier and the certificates identical to 12 digits.

**U3 · P3 · `lex._worst_r2` repeats `_measure`.** Replace its one use (the SLSQP start) with `max(_measure(forms, y)[0].values())`. *Verify:* capped series and frontier identical.

**U4 · P3 · Tables 9/10 unstyled.** With U1 they get the same two-decimal display.

---

## 4. Code: dependency

**D1 · P3 · Checked; keep as is.** Every declared dependency is still used: imported directly, or, like `jinja2`, required by pandas' Styler. Nothing to remove.

**D2 · P2 · decided · Frequently used commands go into the project definition.**
- *Found:* uv has no task runner (uv 0.13). Its native mechanism is `[project.scripts]`. Tested in a throwaway project with this build backend (`uv_build`): `uv run <name>` runs the entry point, passes arguments through, and picks up edits without reinstalling, since the project is installed editable.
- *What:* `src/hedging/commands.py`, one concern (commands for working on the repository), with three commands:
  - **`uv run run-notebook`:** the same as your IDE's "Restart kernel and run all", then save: it executes the notebook in a fresh kernel and writes the outputs into the file, plus a report of errors, stderr and the slowest cells. With `--strict`, warnings count as errors: the verification gate. The name fits because by default it does what clicking does.
  - **`uv run preview-notebook-commit`:** prints the notebook as the commit filter will store it (nbstripout, keeping `keep_output` cells, dropping `metadata.kernelspec`), so you see what a commit would contain before committing. It reads the settings `git config` already holds, so the preview can't drift from the real filter.
  - **`uv run check-types`:** see I1.
- *Also:*
  - `nbclient`, `pyright` and `nbqa` join the `dev` group (nbstripout is already there). Each removes one concern: headless execution, type checking from the command line, checking notebook cells.
  - The README gets a short "Commands" section, which is setup-like and defines the commands (M1).
- *Verify:*
  - all three run after a fresh `uv sync`;
  - after staging, `preview-notebook-commit` equals `git show :notebooks/hedging.ipynb`.

**D3 · decided · `pandas-stubs` pinned in `dev`, for agreement with your editor rather than as a fix.**
- *Found:* the stubs don't remove the errors (28 → 22).
- *Why add them anyway:*
  - they make the command see what your editor sees: Pylance 2026.4.1 bundles pandas stubs version 3.0.5.260730, which exists on PyPI;
  - installed in the project, they're expected to take precedence over Pylance's bundled copy, so the editor and the command then read the same stubs.
- *What:* pin `pandas-stubs==3.0.5.260730` in `dev`, and bump it when Pylance updates.

**D4 · P3 · Drop `from __future__ import annotations`** in `artifacts.py`. It's not needed on Python 3.12.

---

## 5. Code: sprawl (merge duplicates, no forwarding layers)

**S1 · P1 · decided · found · Harvest `plan.md`, then delete it with this file.**

The harvest is done. Each finding has its destination:
- **The solver alternatives tried and dropped:**
  - a semidefinite relaxation needed 13 GB;
  - the convex-concave procedure was correct but took 767 s;
  - SLSQP in growth factors instead of log returns diverged;
  - multi-start seeds were replaced by the bound.

  Destination: a short comment at `_capped`, stating why SLSQP in log returns, from the least volatile series, is the method.
- **Why the figures show "Hedged / unhedged" and not the hedge compounded alone:** the two differ by about the variance the hedge removes, so the hedge alone misreads as a loss. Destination: a docstring note at the view of `hedged_vs_unhedged` (S6).
- **Why figures are saved without `bbox_inches="tight"`:** constrained layout already fits them, and the tight box cost seconds per large figure. Destination: a comment at `art.figure`'s `savefig`.
- **Why some commodity prices are daily:** where FRED has daily prices, they're read at the month-end, because monthly averages smooth returns, measured on Brent. Also why there's no gold: gold, silver and platinum are no longer on FRED. Destination: a comment at `src.COMMODITY_SERIES` (K1), worded without numbers.
- **What limits the sample:** to the notebook (R12).
- **"Later" entries that would vanish:**
  - "stability over time" (the rolling own-currency position) is a research question: a bullet in the notebook's Further research (**A**);
  - "overnight rates are complete on FRED for all six currencies" is a fact for anyone questioning the 3-month rate: a clause in the forward caveats (cell 17, **A**). It comes from an earlier session and isn't rechecked: check it against FRED before writing it (G2).

  Drop both if you prefer.
- **Inconsistencies with the code:** none beyond stale numbers and names, which disappear with the file. The claims audit (G2) found the one wrong claim (R11).
- **History** (earlier designs, review rounds, timings): dropped; git keeps it.

Then delete `plan.md` and `cleanup.md` in the final commit.

**S2 · P1 · Remove `handover/`.** Its framing now opens the notebook; its other proposals were adopted or cut, as recorded in `plan.md` step 8. (`data/processed/` stays: S11 uses it.)

**S3 · P2 · One builder for the (holding, investor) index in `exposure.py`.**
- *Today, four constructions:* `denomination_hedges` (dict of Series plus `rename_axis`), `walk_forward_hedges` (with month), `_removed_per_holding` and `_per_holding_and_investor`.
- *What:* one private `_rows(holdings, months=None)`; `denomination_hedges` as a numpy table through the same rows. With N3 the level-name argument disappears.
- *Verify:* Tables 1, 3–6, 8–10 byte-identical. Keep N3's header change out of this batch.

**S4 · P2 · One function for what hedges earn.**
- `hedge_returns` (fixed positions) and `walk_forward_returns` (monthly positions) compute the same sum for two index shapes.
- *What:* one `hedge_returns(positions, forwards)` accepting both, computed from arrays.
- *Verify:* Figures 1–6, 8 and 9 pixel-identical; Tables 9/10 identical.

**S5 · P2 · One loop for the two comparisons.**
- `denomination_against_risk_minimising` and `out_of_sample` repeat the same loop.
- *What:* a private `_compare(sets, forwards, months, returns_of)`; the two public functions keep their names and documents.
- *Verify:* Tables 9/10 identical.

**S6 · P2 · decided (your direction) · Separate preparing a figure's data from drawing it.**
- *Principle:* the generators (`lex`, `expo`) produce correct results only. Shaping them for a figure (pivots, crosses, ratios, growth curves, home flags) is plotting's job, and so is drawing.
- *Today,* each function in `plots.py` mixes both:
  - `hedged_vs_unhedged`: growth, ratio and variance removed, then drawing;
  - `frontier`: a pivot and the choice of crosses through two glue constants, then drawing and labels;
  - `denomination_against_risk_minimising`: home flags, then drawing.
- *Options:*
  - (a) The sister repo's layout, a `plotting` package:
    - `plotting/plots.py`, the notebook's interface, one correctly named function per figure, which holds the options so the notebook doesn't need them;
    - `plotting/view.py`, the data for a figure;
    - `plotting/draw.py`, matplotlib.
  - (b) The same split inside the one module: each public function calls a private `_view_*` and a private `_draw_*`.
- *Recommendation:* (b) for now. With three figures, (a)'s `plots.py` would mostly be one-line compositions of view and draw, close to the forwarding layer AGENTS.md warns against. (b) gets the separation without the layer. Move to (a) when a figure gains options or the module grows, at which point the interface layer pays for itself.
- *Either way:*
  - `col.VOLATILITY_BOUND` becomes view-internal, since it's only a cross coordinate;
  - `col.R2_BOUND` stays: `lex.frontier` produces it as a result.
- *Verify:* Figures 1–9 pixel-identical.

**S7 · P2 · Don't re-solve the start in `lex.frontier`.**
- *What:* `frontier` receives `lowest`, the least-volatile solution, and still solves `_convex` again for its start. Start from `lowest.series`.
- *Not a warm start:* the warm start measured earlier started each frontier point from the *previous* point (R² differences of 3·10⁻¹²); I declined it because it couples the points. Here the start is the same series recomputed deterministically.
- *Verify:* frontier points identical to the bit.

**S8 · P3 · decided · Drop `art.table(index=…)`.** It's never passed. `figure(save=None)` stays as a real option.

**S9 · P3 · Order inside `artifacts.py`:** the public API first, private helpers last.

**S10 · P3 · Formatting nits.**
- A triple blank line before `plots.frontier`.
- `_capped` has no docstring; it gets one, together with S1's comment.
- `_quadratic`, `_quadratic_gradient` and `_volatility` get one-liners; `_worst_r2` goes with U3.

**S11 · P2 · A · decided (your idea) · Persist the month-end matched panel as a dataset.**
- *Why:* `PROCESSED_SOURCES` is the basis of every result and reusable by others. This reverses the step-0 decision, because the audience is now people outside the notebook.
- *What:*
  - write it to `data/processed/month_end_sources.csv` through the tables' write-if-changed mechanism (an unchanged panel leaves no diff), with a `paths.PROCESSED_DATA_DIR`;
  - the notebook's display cell (14) stays a debug view, not kept;
  - the Processed sources text says what the file holds and gives the line that reads it back;
  - the README's "Data and sources" mentions the file in one line, next to `data/raw/`.
- *Format:* wide with two header rows (group, series), read back by `pd.read_csv(path, header=[0, 1], index_col=0, parse_dates=True)`. It's the panel as the notebook uses it.
- *Verify:* reading the CSV back gives `PROCESSED_SOURCES` to the bit; a second run leaves the file untouched.

**S12 · P3 · decided · Module-internal public names.** `expo.walk_forward_hedges` and `expo.walk_forward_returns` become private (only `out_of_sample` uses them; S4 may merge the second away). `paths.d` stays as it is.

---

## 6. Code: concern (one named home per kind of knowledge)

**K1 · P2 · A · One table of sources, with contents for every series.**
- *Today:* `src.FRED_SERIES` (currency × kind, ids only) and `src.COMMODITY_SERIES` (name × id plus contents) are two shapes of one concern. `fetch_fred` stitches them together, and `panels` reads them through four lookups (rates, exchange rates, yields, commodities).
- *What:*
  - one long table: rows (group, name), columns FRED series and contents;
  - `fetch_fred` iterates one column, and `panels` selects rows by group;
  - the notebook shows one sources table with links and contents for all 23 series;
  - the commodities' quoting currency becomes a column, which also answers N6.
- *Found, the contents from each FRED page:*
  - **Interest rates:** "3-month interbank rate, ⟨area⟩, percent a year, monthly (OECD)", for USA, euro area, Japan, UK, Canada, Switzerland.
  - **Bond yields:** "10-year government bond yield, ⟨area⟩, percent a year, monthly (OECD)"; the euro area is the EA19 aggregate, as the bond caveat says.
  - **Exchange rates:** "USD per EUR, daily noon buying rate in New York (Federal Reserve)"; likewise "JPY per USD", "USD per GBP", "CAD per USD", "CHF per USD", in each series' own quote direction.
  - **Commodities:** as today.
- *Verify:* the processed panel equals today's to the bit.

**K2 · P3 · A · Split the comparisons out of `exposure.py`.** Only if S3–S5 still leave it long.

**K3 · P2 · found · `lex.counted` is `ret.unhedged_returns` for a USD-quoted series.**
- *Found:* converting the constructed series with the formula of `ret.unhedged_returns`, with USD as quoting currency, equals `lex.counted` to 2·10⁻¹⁵ relative, on the same index.
- *What:* `ret.unhedged_returns` gets the quoting currency of holdings outside `col.DENOMINATION` from an argument (the constructed series: USD), and `lex.counted` goes. One home for "count a holding in each investor's currency".
- *Verify:* Table 8 and Figure 6 identical, the CSV byte-identical and the figure pixel-identical.

---

## 7. Code: locality (caveats at the detail)

**L1 · P3 · Quoting-currency fact in `columns.py`.** The comment "Commodity prices are quoted in USD at their sources" states a fact about the sources, away from them. Folded into K1.

**L2 · P3 · Comments that record history.** Keep the reasons, stated as present facts, and drop the history: "~100x" in `_convex` becomes "is far slower"; the adjustText comment becomes "a fixed number of iterations, so the result doesn't depend on the machine's speed".

---

## 8. Change: bounds

You'll check the result. Items marked **A** change what a reader sees or a name; the final report lists each of them with its before and after. Nothing is staged or committed by me.

---

## 9. Change: ground

**G1 · P1 · Before any rename,** grep the package, the notebook, `README.md` and the texts, and list the hits in the batch report.

**G2 · P2 · found · Claims audit.**
- *Checked so far:*

  | Claim | Number | Holds |
  |---|---|---|
  | Foreign bonds: the forwards explain most of the variance | R² ≥ 0.54 | yes |
  | Home bonds: "next to nothing" | largest position 0.19, median 0.04, against about 1 for foreign bonds | yes |
  | Commodities: "sizeable positions for some" for the USD investor | Brent 1.45, US gas 0.73 | yes |
  | Bonds out of sample: the denomination hedge does better | in 83% of cases | yes |
  | Commodities out of sample: the denomination hedge does at least as well | in 67% of cases | yes |
  | Stocks lie above every commodity on the frontier | lowest stock 0.41, highest commodity 0.28 | yes |
  | Every real series lies above the certified bound | by at least 0.033 | yes |
  | Stocks bear "the same" cost of estimating | — | **no**, see R11 |
- *When the texts change (R1–R4, R10–R12),* every new or reworded claim gets the same check before it is written.

---

## 10. Change: verify

**V1 · P1 · Batches sized so the expected diff can be stated exactly.**
- Each batch groups items of one kind whose combined effect can be predicted, and doesn't mix kinds.
- *Per batch:*
  1. Write down the expected diff.
  2. `run-notebook --strict`.
  3. Compare every CSV (bytes) and PNG (pixels) with HEAD; every difference must be on the list.
  4. Check the committed form with `preview-notebook-commit`.
  5. View every figure the batch touches.
- A second run only for batches that touch output generation. Package-only refactors are checked first on the computed tables in a plain Python process.

**V2 · P2 · Cross-reference check after any reordering.** Every "Table n" / "Figure n" referenced must be defined, in order of appearance, and must name the right content. Today all are consistent; R5 removes cells but no table or figure.

---

## 11. Change: IDE diagnostics

**I1 · P1 · decided · found · Reproduce your Pylance list with one command, then fix it.**
- *Found, your setup:*
  - **Pylance:** 2026.4.1 on the VS Code server, which embeds pyright 1.1.414 and bundles pandas stubs 3.0.5.260730.
  - **Settings:** none on the server. With Pylance's defaults (`typeCheckingMode: off`, `diagnosticMode: openFilesOnly`) the command reports nothing, so your editor must have type checking on, probably in your local VS Code user settings, which the remote server doesn't see. `basic` and `standard` both give the same list.
  - **Why `least_explained.py` is missing from your list:** with `openFilesOnly`, Pylance reports only open files, and its errors appear once it's open.
- *Found, the reproduction:* pyright 1.1.414 in `standard` mode with pandas-stubs 3.0.5.260730 reports 21 errors. They cover 11 of your 12 locations, plus `least_explained.py`. The two remaining differences:
  - line 86 carries a different message on the same line;
  - `returns.py:64` (the `*` operator on `Series[Any]`) doesn't reproduce, with either PyPI's or Pylance's own stubs.

  Close enough to work from; your editor stays the final word, as AGENTS.md says.
- *What:*
  - `[tool.pyright]` in `pyproject.toml` (`typeCheckingMode = "standard"`, `include = ["src"]`), with pyright pinned to Pylance's version in `dev`;
  - `uv run check-types` runs it (D2);
  - the notebook's own cells: `check-types` also runs `nbqa pyright` on the notebook. Pylance checks cells, but the pyright CLI can't read `.ipynb`.
    - *Found:* tested, nbQA runs pinned pyright on the notebook, handles the IPython magics, and leaves the file untouched.
    - *Why a dependency:* it replaces exactly the custom code (extracting the cells, dropping the magics, mapping lines back) that I'd otherwise write, so it passes AGENTS.md's dependency test.
    - *Today:* the notebook has 0 errors and 1 warning, the bare `VOLATILITY_CAP` expression that R9 removes.
- *Fixes, each with the change that also makes the code clearer:*
  - `least_explained.py:297–298`: `sum(...)` starts from the integer 0, so start it from a zero matrix;
  - `plots.py:102`: pass `x, y` explicitly instead of unpacking;
  - `plots.py:40`: round the `float(...)` of the value;
  - `exposure.py:45/87`: `col.HOLDING` (N3) replaces the threaded `Hashable` names;
  - `artifacts.py:111/125/150`: annotate what pandas accepts and returns (`Sequence`, `StylerRenderer`), and take `shown` as `DataFrame`;
  - `sources.py:69`: select the column by name instead of `squeeze`;
  - `returns.py:64`: gone in your editor too (a language-server hiccup); nothing to do.

  `typing.cast` only where library typing is wrong (cvxpy constraint lists, numpy overloads), at that line with a short reason. No blanket `# type: ignore`, no type guards spread over the code.
- *Verify:* `check-types` reports 0, and your Problems panel is empty for `src` and the notebook. Outputs unchanged.

**I2 · P3 · Ruff findings.** `zip(strict=True)` (11×), `l` → `ell` in `_bound`, the nested `max` in `_capped_r2_bound`. Optionally `[tool.ruff] line-length = 120`.

---

## 12. Collaboration

**C1 · decided · Project conventions into `agent/STYLE.md`; AGENTS.md small, proposed verbatim at the end.**
- **`agent/STYLE.md`,** the project's style guide:
  - captions below their table or figure;
  - no numbers in prose that a data refresh would make stale;
  - one y scale per figure, tick labels at powers of ten only;
  - an output cell is one simple call, and formatting belongs in the package;
  - kept tables tagged `keep_output`, persisted figures included by a Markdown image cell;
  - one name per concept in the text.
- **AGENTS.md proposal,** written verbatim at the very end with no edit until you agree, kept as small as possible because every bullet costs a line in each review:
  - one bullet pointing to `agent/STYLE.md` for project conventions;
  - **magic strings,** a general principle under Code;
  - **claims to readers:** today *Reporting* and *Verify* govern claims made to you. Nothing governs claims the deliverable makes to its readers: each stated result must follow from what the deliverable computes, checked against the numbers when written. This session three such sentences were too strong until checked, and R11 found a fourth.

**C2 · P3 · Report per batch:** the expected diff, the verification result, and the **A** items with before and after.

---

## 13. Additions found while revising

**M1 · P2 · README: only what defines the repository.**
- Add the "Commands" section (D2) and one line on the processed dataset (S11) to "Data and sources".
- Nothing about sources' origins (that's the notebook's Sources section) or run times, which go stale.

**M2 · P3 · A · found · One wording of the question.**
- *The candidates:*
  - "Does the quoting currency decide how to hedge a stock index?" (the notebook today);
  - "Does the quoting currency of a stock index tell you how to hedge it?" (`pyproject.toml`);
  - a statement like "The quoting currency is not a stock index's currency exposure".
- *The criteria:* the notebook answers what an investor *should* do, it's built to announce its answer in the opening (so a question title doesn't hide it), and it uses "quoting currency" as its term.
- *My pick:* **"Should the quoting currency decide how a stock index is hedged?"** "Should" names the decision the notebook informs; "does … decide" can be read as asking about practice.
- Used verbatim as the notebook's title, the README's first sentence and `pyproject.toml`'s description.

**M3 · P3 · The out-of-sample window as a name.** `ESTIMATION_WINDOW = 60` in the notebook; the text keeps "60 months", since it states the design. G1's grep finds the four places if it ever changes.

---

## Suggested order

Each batch has one kind of change and one predictable diff (V1).

1. **Batch 0, housekeeping, no output change:** S2, S10, S12, D4, L2, I2.
2. **Batch 1, commands:** D2, D3, I1's command. No output change.
3. **Batch 2, package refactor, no output change:** U2, U3, S3, S4, S5, S7, S8, S9, K3. Fast checks on the tables, then one notebook run.
4. **Batch 3, plots split (S6, N5):** all figures pixel-identical.
5. **Batch 4, type errors (I1):** after Batches 2–3, which remove some of them by themselves. No output change.
6. **Batch 5, renames:** N1, N2, N3, N4, U1/U4, M3. Expected diff: these names, file names and table headers only.
7. **Batch 6, structure:** K1, S11, R5, R7, R9, R12. Expected diff: the sources table, the new dataset, the merged text cell, the cap cell and the sample line.
8. **Batch 7, text:** R1–R4, R6 (optional), R10, R11, R13, the S1 destinations (comments, Further research, caveat), M1, M2. Each new claim checked (G2). Gates V1 + V2.
9. **Batch 8, conventions:** `agent/STYLE.md` (C1).
10. **Last:** the verbatim AGENTS.md proposal (C1), and on your word the final commit deleting `plan.md` and `cleanup.md`.
