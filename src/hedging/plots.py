"""Figures. Each public function turns results into a figure in two steps: a ``_view_*`` function
prepares exactly what the figure shows, and a ``_draw_*`` function draws it with matplotlib."""

import matplotlib.pyplot as plt
import pandas as pd
from adjustText import adjust_text
from matplotlib.axis import Axis
from matplotlib.figure import Figure
from matplotlib.ticker import LogFormatterSciNotation, LogLocator, NullFormatter
from matplotlib.transforms import Bbox, ScaledTranslation

from hedging import columns as col
from hedging import exposure as expo

# The colours of the sets of series compared in a figure, in the order they are given.
_SET_COLOURS = ["tab:orange", "tab:green", "tab:purple", "tab:brown"]
# The x position of a cross that bounds a point's volatility rather than its R^2.
_VOLATILITY_BOUND = "volatility lower bound"


def hedged_vs_unhedged(
    unhedged: pd.DataFrame, hedge: pd.DataFrame, title: str, scale_per_column: bool = False
) -> Figure:
    """Growth of one unit held unhedged, held with ``hedge`` added each month, and the ratio of the
    two; investor currencies as rows and the second column level as columns, on a log scale labelled
    at powers of ten, shared by all panels or, with ``scale_per_column``, within each column. Each
    panel's title shows the share of the variance of the monthly returns that the hedge removes."""
    growth, titles = _view_growth(unhedged, hedge)
    return _draw_growth(growth, titles, title, scale_per_column)


def frontier(points: pd.DataFrame, summary: pd.DataFrame, sets: dict[str, pd.DataFrame], title: str) -> Figure:
    """Largest R^2 against largest annualised volatility (log scale, labelled at powers of ten) of the
    frontier ``points`` and of the series in ``summary`` as one line, each point's certificate as a
    cross (its R^2 lower bound where it has one, else its volatility lower bound), the series in
    ``summary`` highlighted, and each of the ``sets`` (rows with R^2 and volatility) in a colour of
    its own; every series labelled by name."""
    line, crosses, marked = _view_frontier(points, summary)
    return _draw_frontier(line, crosses, marked, sets, title)


def denomination_against_risk_minimising(comparison: pd.DataFrame, title: str) -> Figure:
    """Share of variance removed by the risk-minimising hedge against that removed by the denomination
    hedge, one point per (set, holding, investor) row of ``comparison``, one colour per set, hollow
    where the holding is quoted in the investor's currency (the denomination hedge holds nothing),
    with the diagonal where both remove the same."""
    return _draw_comparison(_view_comparison(comparison), title)


def _view_growth(unhedged: pd.DataFrame, hedge: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Growth of one unit unhedged, hedged, and hedged per unit of unhedged; and each panel's title,
    the share of variance the hedge removes, per (investor, holding). The ratio is shown rather than
    the hedge compounded on its own: the hedge moves against the holding, so its gains come in months the holding fell,
    where they count for more in the hedged holding than on their own, and its losses in months it
    rose; compounded alone, it would understate what the hedge adds by about the variance it removes."""
    hedged = unhedged + hedge
    growth = {"Unhedged": (1 + unhedged).cumprod(), "Hedged": (1 + hedged).cumprod()}
    growth["Hedged / unhedged"] = growth["Hedged"] / growth["Unhedged"]

    def title(share: float) -> str:
        # Adding 0.0 turns -0.0, which rounding leaves from tiny negative numbers, into 0.0.
        return f"variance removed {round(share, 2) + 0.0:.2f}"

    return growth, expo.variance_removed(unhedged, hedge).astype(float).map(title).unstack()


def _view_frontier(points: pd.DataFrame, summary: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """The frontier line through ``points`` and the series of ``summary``, ordered by volatility; each
    point's cross (x, y); and the series of ``summary`` with their largest R^2 and volatility."""
    largest = summary[col.LARGEST].unstack("measure")
    bounds = summary[col.LARGEST_BOUND].unstack("measure")
    marked = largest.assign(**{col.R2_BOUND: bounds[col.R2], _VOLATILITY_BOUND: bounds[col.VOLATILITY]})
    line = pd.concat([points, marked]).sort_values(col.VOLATILITY)
    has_r2_bound = line[col.R2_BOUND].notna()
    crosses = pd.DataFrame({
        "x": line[col.VOLATILITY].where(has_r2_bound, line[_VOLATILITY_BOUND]),
        "y": line[col.R2_BOUND].where(has_r2_bound, line[col.R2]),
    })
    return line, crosses, marked


def _view_comparison(comparison: pd.DataFrame) -> pd.DataFrame:
    """``comparison`` with a column ``home``: whether the holding is quoted in the investor's currency."""
    home = [col.DENOMINATION[holding] == investor for _, holding, investor in comparison.index]
    return comparison.assign(home=home)


def _draw_growth(
    growth: dict[str, pd.DataFrame], titles: pd.DataFrame, title: str, scale_per_column: bool
) -> Figure:
    columns = list(growth["Unhedged"].columns.unique(1))
    fig, axes = plt.subplots(
        len(col.CURRENCIES), len(columns), sharex=True, sharey="col" if scale_per_column else True,
        figsize=(15, 10), layout="constrained", squeeze=False,
    )
    fig.suptitle(title, fontsize=32)

    for row_axes, investor in zip(axes, col.CURRENCIES, strict=True):
        row_axes[0].set_ylabel(investor)
        for ax, column in zip(row_axes, columns, strict=True):
            for label, values in growth.items():
                ax.plot(values[investor, column], label=label)
            ax.set_title(str(titles.loc[investor, column]), loc="left", fontsize=9, pad=2)
            ax.set_yscale("log")
            _label_powers_of_ten(ax.yaxis, numticks=2)
            ax.tick_params(axis="x", rotation=90)
    for ax, column in zip(axes[-1], columns, strict=True):
        ax.set_xlabel(column)

    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper right", fontsize=12)
    plt.close(fig)
    return fig


def _draw_frontier(
    line: pd.DataFrame, crosses: pd.DataFrame, marked: pd.DataFrame, others: dict[str, pd.DataFrame], title: str
) -> Figure:
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    fig.suptitle(title, fontsize=20)
    ax.plot(line[col.VOLATILITY], line[col.R2], marker="o", color="tab:blue", label="Lowest largest R²")
    sets = {"Constructed series": (marked, "tab:red"), **{
        label: (table, colour)
        for (label, table), colour in zip(others.items(), _SET_COLOURS, strict=False)
    }}
    for label, (table, colour) in sets.items():
        ax.plot(table[col.VOLATILITY], table[col.R2], linestyle="none", marker="o", markersize=7, color=colour,
                zorder=3, label=label)
    # Drawn last, so no marker hides a bound.
    ax.plot(crosses["x"], crosses["y"], linestyle="none", marker="x", color="black", markersize=10, zorder=4,
            label="Proven bound")
    ax.set_xscale("log")
    _label_powers_of_ten(ax.xaxis)
    ax.set_xlabel("largest annualised volatility over investor currencies")
    ax.set_ylabel("largest R² over investor currencies")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper right")
    # Each label starts a little up and right of its marker. adjust_text then moves the labels that
    # collide with each other or with a marker (a box the size of a cross around every marker) and
    # draws a line from each label to its marker. It works in display coordinates, so the layout is
    # settled first, and it runs a fixed number of iterations instead of its default one-second time
    # limit, so the result does not depend on the machine's speed.
    fig.draw_without_rendering()
    to_data = ax.transData.inverted()
    nudge = ax.transData + ScaledTranslation(5 / 72, 3 / 72, fig.dpi_scale_trans)
    labelled = pd.concat({label: table for label, (table, _) in sets.items()})
    labels = []
    for label, name, volatility, r2 in zip(
        labelled.index.get_level_values(0), labelled.index.get_level_values(1),
        labelled[col.VOLATILITY], labelled[col.R2], strict=True,
    ):
        x, y = to_data.transform(nudge.transform((volatility, r2)))
        labels.append(ax.text(x, y, name, fontsize=8, color=sets[label][1]))
    radius = 5 / 72 * fig.dpi
    every = pd.concat([line, labelled])
    markers = [
        Bbox(to_data.transform(ax.transData.transform((x, y)) + [[-radius, -radius], [radius, radius]]))
        for x, y in zip(every[col.VOLATILITY], every[col.R2], strict=True)
    ]
    adjust_text(labels, target_x=list(labelled[col.VOLATILITY]), target_y=list(labelled[col.R2]), objects=markers,
                avoid_self=False, iter_lim=100, ax=ax, arrowprops={"arrowstyle": "-", "color": "grey", "lw": 0.5})
    plt.close(fig)
    return fig


def _draw_comparison(points: pd.DataFrame, title: str) -> Figure:
    fig, ax = plt.subplots(figsize=(8, 8), layout="constrained")
    fig.suptitle(title, fontsize=20)
    for (label, table), colour in zip(points.groupby(level=0, sort=False), _SET_COLOURS, strict=False):
        x, y, home = table[col.DENOMINATION_HEDGE], table[col.RISK_MINIMISING_HEDGE], table["home"]
        ax.scatter(x[~home], y[~home], s=25, color=colour, label=label)
        ax.scatter(x[home], y[home], s=25, facecolors="none", edgecolors=colour)
    ax.scatter([], [], s=25, facecolors="none", edgecolors="grey", label="Quoted in the investor's currency")
    ax.axline((0, 0), (1, 1), color="grey", linewidth=1, zorder=0, label="Both remove the same")
    ax.axvline(0, color="grey", linewidth=0.5, linestyle=":", zorder=0)
    ax.set_xlabel(f"share of variance removed by the {col.DENOMINATION_HEDGE}")
    ax.set_ylabel(f"share of variance removed by the {col.RISK_MINIMISING_HEDGE}")
    ax.legend(loc="lower right")
    plt.close(fig)
    return fig


def _label_powers_of_ten(axis: Axis, numticks: int | None = None) -> None:
    """Major ticks labelled at powers of ten only, unlabelled minor ticks at 2 to 9 times them."""
    axis.set_major_locator(LogLocator(base=10, numticks=numticks) if numticks else LogLocator(base=10))
    axis.set_major_formatter(LogFormatterSciNotation())
    axis.set_minor_locator(LogLocator(base=10, subs=range(2, 10)))
    axis.set_minor_formatter(NullFormatter())
