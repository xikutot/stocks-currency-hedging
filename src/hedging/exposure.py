import numpy as np
import pandas as pd

from hedging import columns as col


def optimal_hedges(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Each investor's risk-minimising hedge per holding, as the currency exposure it enters:
    the opposite of the forward combination that best explains the holding's return counted in
    the investor's currency. Positive buys the currency forward, negative sells it; the currency
    columns of each row sum to zero. Column R² is the share of the variance of the holding's monthly
    return that the forwards explain, which is the share that holding the hedge removes. ``unhedged``
    has the investor as its first column level and the holding as its second."""
    table = _risk_minimising_legs(*_arrays(unhedged, forwards))
    return _per_holding_and_investor(table, unhedged, [*col.CURRENCIES, col.R2])


def denomination_hedges(markets: list[str]) -> pd.DataFrame:
    """Each investor's denomination hedge per market in ``markets``, one row per (market, investor) and
    one column per currency: sell the market's quoting currency and buy the investor's own, one unit
    each per unit of the holding; nothing where the two coincide. Column R² is empty, because the
    hedge is set by rule, not fitted to returns."""
    rows = {}
    for market in markets:
        for investor in col.CURRENCIES:
            legs = pd.Series(0.0, index=col.CURRENCIES)
            legs[col.DENOMINATION[market]] -= 1.0
            legs[investor] += 1.0
            legs[col.R2] = np.nan
            rows[(market, investor)] = legs
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis(["market", "investor"])


def hedge_returns(hedges: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Monthly return, per unit of the holding's value, of entering each hedge's currency exposures
    with one-month forwards against the investor's currency: buying currency x earns the opposite of
    the forward long the investor's currency and short x. ``hedges`` has one row per (holding,
    investor) and one column per currency; the result has one column per (investor, holding)."""
    holding = hedges.index.names[0]
    returns = {
        (investor, name): -(forwards[investor][col.CURRENCIES] @ hedges.loc[(name, investor), col.CURRENCIES])
        for investor in col.CURRENCIES
        for name in hedges.index.unique(0)
    }
    return pd.DataFrame(returns).rename_axis(columns=["investor", holding])


def variance_removed(unhedged: pd.DataFrame, hedge: pd.DataFrame) -> pd.Series:
    """Share of the variance of each column's monthly return that adding the monthly return of
    ``hedge`` removes; negative where the hedge adds variance."""
    return 1 - (unhedged + hedge).var() / unhedged.var()


def walk_forward_hedges(
    unhedged: pd.DataFrame, forwards: pd.DataFrame, window: int, quoting_only: bool = False
) -> pd.DataFrame:
    """Each month's risk-minimising hedge, fitted on the ``window`` months before it only, from the
    month after the first window on; one row per (month, holding, investor), one column per currency.
    With ``quoting_only`` the hedge holds only the forward against the holding's quoting currency:
    the denomination hedge's currency with its size fitted, nothing where it is the investor's."""
    returns, forward = _arrays(unhedged, forwards)
    holdings = list(unhedged.columns.unique(1))
    quoting = [col.CURRENCIES.index(col.DENOMINATION[h]) for h in holdings]
    tables = []
    for end in range(window, len(forwards)):
        past = slice(end - window, end)
        if quoting_only:
            tables.append(_quoting_currency_legs(returns[:, past], forward[:, past], quoting))
        else:
            tables.append(_risk_minimising_legs(returns[:, past], forward[:, past])[..., :-1])
    rows = pd.MultiIndex.from_product(
        [forwards.index[window:], holdings, col.CURRENCIES], names=["month", unhedged.columns.names[1], "investor"]
    )
    return pd.DataFrame(np.stack(tables).reshape(len(rows), -1), index=rows, columns=col.CURRENCIES)


def walk_forward_returns(positions: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Monthly return, per unit of the holding's value, of entering each month that month's currency
    exposures in ``positions`` (one row per (month, holding, investor)) with one-month forwards, as
    ``hedge_returns`` does for fixed exposures; one column per (investor, holding)."""
    months = positions.index.unique(0)
    returns = {}
    for investor in col.CURRENCIES:
        investor_forwards = forwards.loc[months, investor][col.CURRENCIES]
        for name in positions.index.unique(1):
            returns[(investor, name)] = -(investor_forwards * positions.xs((name, investor), level=[1, 2])).sum(axis=1)
    return pd.DataFrame(returns).rename_axis(columns=["investor", positions.index.names[1]])


def denomination_against_risk_minimising(sets: dict[str, pd.DataFrame], forwards: pd.DataFrame) -> pd.DataFrame:
    """Share of the variance removed by the denomination hedge and by the risk-minimising hedge for
    each holding of each set of unhedged returns (investor as first column level), one row per (set,
    holding, investor) in the order given. The risk-minimising share is its R², measured on the
    sample it was fitted to."""
    tables = {}
    for name, unhedged in sets.items():
        hedges = {
            col.DENOMINATION_HEDGE: denomination_hedges(list(unhedged.columns.unique(1))),
            col.RISK_MINIMISING_HEDGE: optimal_hedges(unhedged, forwards),
        }
        tables[name] = _removed_per_holding(
            {label: variance_removed(unhedged, hedge_returns(hedge, forwards)) for label, hedge in hedges.items()},
            unhedged,
        )
    return pd.concat(tables, names=["set"])


def out_of_sample(sets: dict[str, pd.DataFrame], forwards: pd.DataFrame, window: int) -> pd.DataFrame:
    """As ``denomination_against_risk_minimising``, over the months after the first ``window`` only,
    with the fitted denomination hedge and the risk-minimising hedge refitted every month on the
    ``window`` months before it only, so each is known before the month it hedges."""
    months = forwards.index[window:]
    tables = {}
    for name, unhedged in sets.items():
        hedge = {
            col.DENOMINATION_HEDGE: hedge_returns(denomination_hedges(list(unhedged.columns.unique(1))), forwards),
            col.FITTED_DENOMINATION_HEDGE: walk_forward_returns(
                walk_forward_hedges(unhedged, forwards, window, quoting_only=True), forwards
            ),
            col.RISK_MINIMISING_HEDGE: walk_forward_returns(walk_forward_hedges(unhedged, forwards, window), forwards),
        }
        tables[name] = _removed_per_holding(
            {label: variance_removed(unhedged.loc[months], returns.loc[months]) for label, returns in hedge.items()},
            unhedged,
        )
    return pd.concat(tables, names=["set"])


def comparison_summary(comparison: pd.DataFrame) -> pd.DataFrame:
    """Per set (first index level of ``comparison``): the median share of variance removed by each
    hedge, the median by which the risk-minimising hedge removes more than the denomination hedge
    ("difference"), and the share of holdings and investors for whom the denomination hedge adds
    variance ("denomination adds variance")."""
    by_set = comparison.groupby(level=0, sort=False)
    gap = comparison[col.RISK_MINIMISING_HEDGE] - comparison[col.DENOMINATION_HEDGE]
    summary = by_set.median()
    summary["difference"] = gap.groupby(level=0, sort=False).median()
    adds = comparison[col.DENOMINATION_HEDGE].lt(0)
    summary["denomination adds variance"] = adds.groupby(level=0, sort=False).mean()
    return summary


def _removed_per_holding(removed: dict[str, pd.Series], unhedged: pd.DataFrame) -> pd.DataFrame:
    """``removed`` (one series per hedge, indexed by (investor, holding)) as one table with one row per
    (holding, investor), holdings in the order of ``unhedged``."""
    holdings = list(unhedged.columns.unique(1))
    rows = pd.MultiIndex.from_product([holdings, col.CURRENCIES], names=[unhedged.columns.names[1], "investor"])
    return pd.DataFrame(removed).swaplevel().reindex(rows)


def _arrays(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """``unhedged`` as (investor, month, holding) and ``forwards`` as (investor, month, short
    currency), as plain arrays: the fits below run once per month in the walk-forward test, where
    pandas indexing would cost more than the regressions."""
    holdings = list(unhedged.columns.unique(1))
    return (
        np.stack([unhedged[investor][holdings].to_numpy() for investor in col.CURRENCIES]),
        np.stack([forwards[investor][col.CURRENCIES].to_numpy() for investor in col.CURRENCIES]),
    )


def _risk_minimising_legs(returns: np.ndarray, forwards: np.ndarray) -> np.ndarray:
    """For arrays from ``_arrays``: each investor's risk-minimising currency exposures per holding and
    their R², as (holding, investor, currency and R²)."""
    investors, months, holdings = returns.shape
    table = np.empty((holdings, investors, len(col.CURRENCIES) + 1))
    for j in range(investors):
        others = [k for k in range(len(col.CURRENCIES)) if k != j]
        regressors = np.column_stack([np.ones(months), forwards[j][:, others]])
        coefficients = np.linalg.lstsq(regressors, returns[j], rcond=None)[0]
        residuals = returns[j] - regressors @ coefficients
        table[:, j, others] = coefficients[1:].T
        table[:, j, j] = -coefficients[1:].sum(axis=0)
        table[:, j, -1] = 1 - residuals.var(axis=0, ddof=1) / returns[j].var(axis=0, ddof=1)
    return table


def _quoting_currency_legs(returns: np.ndarray, forwards: np.ndarray, quoting: list[int]) -> np.ndarray:
    """For arrays from ``_arrays``: each investor's exposure per holding fitted on the forward against
    the holding's quoting currency (position ``quoting``) alone, as (holding, investor, currency)."""
    investors, months, holdings = returns.shape
    table = np.zeros((holdings, investors, len(col.CURRENCIES)))
    for j in range(investors):
        foreign = [i for i in range(holdings) if quoting[i] != j]
        currencies = [quoting[i] for i in foreign]
        held, forward = returns[j][:, foreign], forwards[j][:, currencies]
        held, forward = held - held.mean(axis=0), forward - forward.mean(axis=0)
        # With one forward and an intercept, least squares gives cov(return, forward) / var(forward).
        slopes = (held * forward).sum(axis=0) / (forward * forward).sum(axis=0)
        table[foreign, j, currencies] = slopes
        table[foreign, j, j] = -slopes
    return table


def _per_holding_and_investor(table: np.ndarray, unhedged: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """A (holding, investor, column) array as a table with one row per (holding, investor)."""
    rows = pd.MultiIndex.from_product(
        [list(unhedged.columns.unique(1)), col.CURRENCIES], names=[unhedged.columns.names[1], "investor"]
    )
    return pd.DataFrame(table.reshape(len(rows), -1), index=rows, columns=columns)

