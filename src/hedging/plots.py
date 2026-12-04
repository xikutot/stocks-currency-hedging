import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure

from hedging import columns as col


def hedged_vs_unhedged(unhedged: pd.DataFrame, hedged: pd.DataFrame) -> Figure:
    """Growth of one unit, investor currencies as rows and markets as columns, log scale."""
    fig, axes = plt.subplots(
        len(col.CURRENCIES), len(col.MARKETS),
        sharex=True, sharey=True, figsize=(15, 10), layout="constrained",
    )
    fig.suptitle("Hedged vs Unhedged", fontsize=32)

    for row, investor in zip(axes, col.CURRENCIES):
        row[0].set_ylabel(investor)
        for ax, market in zip(row, col.MARKETS):
            for returns, label in ((unhedged, "Unhedged"), (hedged, "Hedged")):
                ax.plot((1 + returns[investor, market]).cumprod(), label=label)
            ax.set_yscale("log")
            ax.tick_params(axis="x", rotation=90)
    for ax, market in zip(axes[-1], col.MARKETS):
        ax.set_xlabel(market)

    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper right", fontsize=12)
    plt.close(fig)
    return fig
