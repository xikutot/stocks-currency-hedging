# stocks-currency-hedging

Does the quoting currency of a stock index tell you how to hedge it? The currency an asset is quoted in is bookkeeping, but a hedge is a real position, which only reduces risk if the holding moves with the currency it sells. The notebook [`notebooks/hedging.ipynb`](notebooks/hedging.ipynb) measures this from raw data for six stock indices and investors in six currencies, with government bonds, time-shifted stock returns and commodities as controls. Its answer: the quoting currency is the right hedge for government bonds, but not for stock indices.

## Setup

Install [uv](https://docs.astral.sh/uv/), then:

```bash
uv sync
uv run nbstripout --install
git config filter.nbstripout.extrakeys metadata.kernelspec
```

Open [`notebooks/hedging.ipynb`](notebooks/hedging.ipynb) in Jupyter or VS Code, select the environment created by `uv sync`, and run all cells.

The last two commands install and configure the commit filter, which keeps execution metadata and untagged outputs out of the committed notebook.

## Data and sources

[`data/raw/`](data/raw) holds the collected source data. Running the notebook writes figures to [`notebooks/figures/`](notebooks/figures) and tables to [`notebooks/tables/`](notebooks/tables). The sources are listed in the notebook.

## License and third-party rights

CC0 1.0 applies only to copyright and related rights, if any, that I hold in my own contributions to this repository, including my original charts, documentation, and any rights I hold in the selection or arrangement of the compilation. See [LICENSE](LICENSE).

This does not grant, waive, or claim ownership of rights belonging to third parties in source documents or data. Source links are provided for provenance; they do not mean that the underlying data are licensed under CC0. Any applicable third-party rights remain unaffected.
