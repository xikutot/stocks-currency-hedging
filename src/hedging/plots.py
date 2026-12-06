import matplotlib.pyplot as plt
import pandas as pd
from adjustText import adjust_text
from matplotlib.figure import Figure
from matplotlib.ticker import LogFormatterSciNotation, LogLocator, NullFormatter
from matplotlib.transforms import Bbox, ScaledTranslation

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



def frontier(frontier: pd.DataFrame, summary: pd.DataFrame, others: dict[str, pd.DataFrame], title: str) -> Figure:
    """Largest R^2 against largest annualised volatility (log scale, labelled at powers of ten) of the
    rows of ``frontier`` and of the series in ``summary`` as one line, each point's certificate as a
    cross (its R^2 lower bound where it has one, else its volatility lower bound), the series in
    ``summary`` highlighted, and each set in ``others`` (rows with R^2 and volatility) in a colour of
    its own; every series labelled by name."""
    largest = summary[col.LARGEST].unstack("measure")
    bounds = summary[col.LARGEST_BOUND].unstack("measure")
    marked = largest.assign(**{col.R2_BOUND: bounds[col.R2], col.VOLATILITY_BOUND: bounds[col.VOLATILITY]})
    points = pd.concat([frontier, marked]).sort_values(col.VOLATILITY)
    has_r2_bound = points[col.R2_BOUND].notna()
    crosses_x = points[col.VOLATILITY].where(has_r2_bound, points[col.VOLATILITY_BOUND])
    crosses_y = points[col.R2_BOUND].where(has_r2_bound, points[col.R2])
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    fig.suptitle(title, fontsize=20)
    ax.plot(points[col.VOLATILITY], points[col.R2], marker="o", color="tab:blue", label="Lowest largest R²")
    sets = {"Constructed series": (marked, "tab:red"), **{
        label: (table, colour)
        for (label, table), colour in zip(others.items(), ["tab:orange", "tab:green", "tab:purple", "tab:brown"])
    }}
    for label, (table, colour) in sets.items():
        ax.plot(table[col.VOLATILITY], table[col.R2], linestyle="none", marker="o", markersize=7, color=colour,
                zorder=3, label=label)
    # Drawn last, so no marker hides a bound.
    ax.plot(crosses_x, crosses_y, linestyle="none", marker="x", color="black", markersize=10, zorder=4,
            label="Proven bound")
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(LogLocator(base=10))
    ax.xaxis.set_major_formatter(LogFormatterSciNotation())
    ax.xaxis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("largest annualised volatility over investor currencies")
    ax.set_ylabel("largest R² over investor currencies")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper right")
    # Each label starts a little up and right of its marker. adjust_text then moves the labels that
    # collide with each other or with a marker (a box the size of a cross around every marker) and
    # draws a line from each label to its marker. It works in display coordinates, so the layout is
    # settled first, and it runs a fixed number of iterations instead of its default one-second time
    # limit, which made the result depend on the machine's speed.
    fig.draw_without_rendering()
    to_data = ax.transData.inverted()
    nudge = ax.transData + ScaledTranslation(5 / 72, 3 / 72, fig.dpi_scale_trans)
    labelled = pd.concat({label: table for label, (table, _) in sets.items()})
    labels = [
        ax.text(*to_data.transform(nudge.transform((row[col.VOLATILITY], row[col.R2]))), name, fontsize=8,
                color=sets[label][1])
        for (label, name), row in labelled.iterrows()
    ]
    radius = 5 / 72 * fig.dpi
    every = pd.concat([points, labelled])
    markers = [
        Bbox(to_data.transform(ax.transData.transform((x, y)) + [[-radius, -radius], [radius, radius]]))
        for x, y in zip(every[col.VOLATILITY], every[col.R2])
    ]
    adjust_text(labels, target_x=list(labelled[col.VOLATILITY]), target_y=list(labelled[col.R2]), objects=markers,
                avoid_self=False, iter_lim=100, ax=ax, arrowprops=dict(arrowstyle="-", color="grey", lw=0.5))
    plt.close(fig)
    return fig
