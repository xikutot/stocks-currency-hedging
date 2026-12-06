import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import LogFormatterSciNotation, LogLocator, NullFormatter

from hedging import columns as col


def hedged_vs_unhedged(
    unhedged: pd.DataFrame, hedge: pd.DataFrame, title: str, scale_per_column: bool = False
) -> Figure:
    """Growth of one unit held unhedged, held with ``hedge`` added each month, and the ratio of the
    two; investor currencies as rows and the second column level as columns, on a log scale labelled
    at powers of ten, shared by all panels or, with ``scale_per_column``, within each column. Each
    panel's title shows the share of the variance of the monthly returns that the hedge removes."""
    hedged = unhedged + hedge
    growth = {"Unhedged": (1 + unhedged).cumprod(), "Hedged": (1 + hedged).cumprod()}
    growth["Hedged / unhedged"] = growth["Hedged"] / growth["Unhedged"]
    removed = (1 - hedged.var() / unhedged.var()).unstack()
    columns = list(unhedged.columns.unique(1))

    fig, axes = plt.subplots(
        len(col.CURRENCIES), len(columns), sharex=True, sharey="col" if scale_per_column else True,
        figsize=(15, 10), layout="constrained", squeeze=False,
    )
    fig.suptitle(title, fontsize=32)

    for row_axes, investor in zip(axes, col.CURRENCIES):
        row_axes[0].set_ylabel(investor)
        for ax, column in zip(row_axes, columns):
            for label, values in growth.items():
                ax.plot(values[investor, column], label=label)
            # Adding 0.0 turns -0.0, which rounding leaves from tiny negative numbers, into 0.0.
            shown = round(removed.loc[investor, column], 2) + 0.0
            ax.set_title(f"variance removed {shown:.2f}", loc="left", fontsize=9, pad=2)
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(LogLocator(base=10, numticks=2))
            ax.yaxis.set_major_formatter(LogFormatterSciNotation())
            ax.yaxis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
            ax.yaxis.set_minor_formatter(NullFormatter())
            ax.tick_params(axis="x", rotation=90)
    for ax, column in zip(axes[-1], columns):
        ax.set_xlabel(column)

    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper right", fontsize=12)
    plt.close(fig)
    return fig



def frontier(frontier: pd.DataFrame, summary: pd.DataFrame, title: str) -> Figure:
    """Largest R^2 against largest annualised volatility (log scale, labelled at powers of ten) of the
    rows of ``frontier`` and of the series in ``summary`` as one line, each point's certificate as a
    cross (its R^2 lower bound where it has one, else its volatility lower bound), and the series in
    ``summary`` highlighted and labelled by name."""
    largest = summary[col.LARGEST].unstack("measure")
    bounds = summary[col.LARGEST_BOUND].unstack("measure")
    marked = largest.assign(**{col.R2_BOUND: bounds[col.R2], col.VOLATILITY_BOUND: bounds[col.VOLATILITY]})
    points = pd.concat([frontier, marked]).sort_values(col.VOLATILITY)
    has_r2_bound = points[col.R2_BOUND].notna()
    crosses_x = points[col.VOLATILITY].where(has_r2_bound, points[col.VOLATILITY_BOUND])
    crosses_y = points[col.R2_BOUND].where(has_r2_bound, points[col.R2])
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    fig.suptitle(title, fontsize=20)
    ax.plot(points[col.VOLATILITY], points[col.R2], marker="o", label="Lowest largest R²")
    ax.plot(crosses_x, crosses_y, linestyle="none", marker="x", color="black", markersize=10,
            label="Proven bound")
    ax.plot(marked[col.VOLATILITY], marked[col.R2], linestyle="none", marker="o", markersize=10, color="red",
            zorder=3, label="Constructed series")
    for name, row in marked.iterrows():
        ax.annotate(name, (row[col.VOLATILITY], row[col.R2]), xytext=(8, 8), textcoords="offset points")
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(LogLocator(base=10))
    ax.xaxis.set_major_formatter(LogFormatterSciNotation())
    ax.xaxis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("largest annualised volatility over investor currencies")
    ax.set_ylabel("largest R² over investor currencies")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper right")
    plt.close(fig)
    return fig
