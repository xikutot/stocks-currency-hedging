# Style

Conventions of this project's notebook and package. AGENTS.md says how to work; this file says what
the result looks like here.

## Notebook

- **Structure:** the opening says what the notebook will show, the chapters show it, the conclusion
  sums it up; the outline after the opening lists the chapters with their tables and figures.
- **Output cells:** one simple call (`art.table(...)`, `art.figure(...)`, `art.value(...)`,
  `art.text(...)`); rounding, formatting and styling belong in the package.
- **Kept outputs:** cells whose output belongs in the committed notebook (tables, texts, single
  values) are tagged `keep_output`. Figures are saved through `art.figure(..., save=...)` and shown
  by a Markdown image cell, so the committed notebook holds no image data.
- **Captions:** below their table or figure, starting "**Table n.**" / "**Figure n.**", numbered in
  order of appearance.
- **Numbers in prose:** none that a data refresh would change. Numbers that matter are shown as
  computed outputs (a kept table or value), not written into the text.
- **Claims:** a reading states only what the notebook computes, checked against the numbers when
  written. Background facts (where a commodity trades) are kept to what the argument needs.
- **Caveats:** at the section where the assumption is made; only caveats of the whole study go to
  the conclusion.
- **Terms:** one name per concept, used everywhere (for example "denomination hedge" for the
  position that sells the quoting currency, "shifted stock returns" for that control).

## Figures

- One y scale per figure, shared by all panels, unless a figure states otherwise in its caption.
- Log scales are labelled at powers of ten only, with unlabelled minor ticks at 2 to 9 times them.
- A figure function prepares what the figure shows (`_view_*`) separately from drawing it
  (`_draw_*`); the computations that produce results don't prepare them for figures.
- Saved figures are byte-stable across runs: no time limits or random seeds that depend on the
  machine.

## Package

- Every name used across modules or in the notebook has one home (`columns.py` for names of
  currencies, markets, groups and table columns; `sources.py` for the source series).
- Docstrings describe what a function returns; a comment states a reason at the line it concerns.
- The texts in `notebooks/texts/` are the problem statement and proof that `least_explained.py`
  implements; a change to either keeps to the other.
