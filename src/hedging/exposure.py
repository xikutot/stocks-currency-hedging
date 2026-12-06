from collections.abc import Callable

import numpy as np
import pandas as pd

from hedging import columns as col


def risk_minimising_hedges(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Each investor's risk-minimising hedge per holding, as the currency exposure it enters:
    the opposite of the forward combination that best explains the holding's return counted in
    the investor's currency. Positive buys the currency forward, negative sells it; the currency
    columns of each row sum to zero. Column R² is the share of the variance of the holding's monthly
    return that the forwards explain, which is the share that holding the hedge removes. ``unhedged``
    has the investor as its first column level and the holding as its second."""
    table = _risk_minimising_legs(*_arrays(unhedged, forwards))
    return pd.DataFrame(table.reshape(-1, table.shape[-1]), index=_rows(_holdings(unhedged)), columns=[*col.CURRENCIES, col.R2])


def denomination_hedges(markets: list[str]) -> pd.DataFrame:
    """Each investor's denomination hedge per market in ``markets``, one row per (holding, investor) and
    one column per currency: sell the market's quoting currency and buy the investor's own, one unit
    each per unit of the holding; nothing where the two coincide. Column R² is empty, because the
    hedge is set by rule, not fitted to returns."""
    table = np.zeros((len(markets), len(col.CURRENCIES), len(col.CURRENCIES) + 1))
    for i, market in enumerate(markets):
        table[i, :, col.CURRENCIES.index(col.DENOMINATION[market])] -= 1.0
        for j in range(len(col.CURRENCIES)):
            table[i, j, j] += 1.0
    table[..., -1] = np.nan
    rows = _rows(markets)
    return pd.DataFrame(table.reshape(len(rows), -1), index=rows, columns=[*col.CURRENCIES, col.R2])


def hedge_returns(hedges: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Monthly return, per unit of the holding's value, of entering each hedge's currency exposures
    with one-month forwards against the investor's currency: buying currency x earns the opposite of
    the forward long the investor's currency and short x. ``hedges`` has one column per currency and
    one row per (holding, investor) for a hedge held unchanged, or per (month, holding, investor)
    for one that changes every month, in which case only those months are returned. The result has
    one column per (investor, holding)."""
    monthly = hedges.index.nlevels == 3
    months = hedges.index.unique(0) if monthly else forwards.index
    holdings = hedges.index.unique(-2)
    returns = {}
    for investor in col.CURRENCIES:
        investor_forwards = forwards.loc[months, investor][col.CURRENCIES].to_numpy()
        for name in holdings:
            if monthly:
                exposure = hedges.xs((name, investor), level=[1, 2])[col.CURRENCIES].to_numpy()
            else:
                exposure = hedges.loc[(name, investor), col.CURRENCIES].to_numpy(dtype=float)
            returns[(investor, name)] = -(investor_forwards * exposure).sum(axis=1)
    return pd.DataFrame(returns, index=months).rename_axis(columns=["investor", col.HOLDING])


def variance_removed(unhedged: pd.DataFrame, hedge: pd.DataFrame) -> pd.Series:
    """Share of the variance of each column's monthly return that adding the monthly return of
    ``hedge`` removes; negative where the hedge adds variance."""
    return 1 - (unhedged + hedge).var() / unhedged.var()


def denomination_against_risk_minimising(sets: dict[str, pd.DataFrame], forwards: pd.DataFrame) -> pd.DataFrame:
    """Share of the variance removed by the denomination hedge and by the risk-minimising hedge for
    each holding of each set of unhedged returns (investor as first column level), one row per (set,
    holding, investor) in the order given. The risk-minimising share is its R², measured on the
    sample it was fitted to."""

    def returns_of(unhedged: pd.DataFrame) -> dict[str, pd.DataFrame]:
        return {
            col.DENOMINATION_HEDGE: hedge_returns(denomination_hedges(_holdings(unhedged)), forwards),
            col.RISK_MINIMISING_HEDGE: hedge_returns(risk_minimising_hedges(unhedged, forwards), forwards),
        }

    return _compare(sets, forwards.index, returns_of)


def out_of_sample(sets: dict[str, pd.DataFrame], forwards: pd.DataFrame, window: int) -> pd.DataFrame:
    """As ``denomination_against_risk_minimising``, over the months after the first ``window`` only,
    with the fitted denomination hedge and the risk-minimising hedge refitted every month on the
    ``window`` months before it only, so each is known before the month it hedges."""

    def returns_of(unhedged: pd.DataFrame) -> dict[str, pd.DataFrame]:
        return {
            col.DENOMINATION_HEDGE: hedge_returns(denomination_hedges(_holdings(unhedged)), forwards),
            col.FITTED_DENOMINATION_HEDGE: hedge_returns(
                _walk_forward_hedges(unhedged, forwards, window, quoting_only=True), forwards
            ),
            col.RISK_MINIMISING_HEDGE: hedge_returns(_walk_forward_hedges(unhedged, forwards, window), forwards),
        }

    return _compare(sets, forwards.index[window:], returns_of)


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


def _compare(
    sets: dict[str, pd.DataFrame],
    months: pd.Index,
    returns_of: Callable[[pd.DataFrame], dict[str, pd.DataFrame]],
) -> pd.DataFrame:
    """Share of the variance removed over ``months`` by each hedge whose returns ``returns_of`` gives
    for a set's unhedged returns; one row per (set, holding, investor), one column per hedge."""
    tables = {}
    for name, unhedged in sets.items():
        removed = {
            label: variance_removed(unhedged.loc[months], returns.loc[months])
            for label, returns in returns_of(unhedged).items()
        }
        tables[name] = pd.DataFrame(removed).swaplevel().reindex(_rows(_holdings(unhedged)))
    return pd.concat(tables, names=["set"])


def _walk_forward_hedges(
    unhedged: pd.DataFrame, forwards: pd.DataFrame, window: int, quoting_only: bool = False
) -> pd.DataFrame:
    """Each month's risk-minimising hedge, fitted on the ``window`` months before it only, from the
    month after the first window on; one row per (month, holding, investor), one column per currency.
    With ``quoting_only`` the hedge holds only the forward against the holding's quoting currency:
    the denomination hedge's currency with its size fitted, nothing where it is the investor's."""
    returns, forward = _arrays(unhedged, forwards)
    quoting = [col.CURRENCIES.index(col.DENOMINATION[h]) for h in _holdings(unhedged)]
    tables = []
    for end in range(window, len(forwards)):
        past = slice(end - window, end)
        if quoting_only:
            tables.append(_quoting_currency_legs(returns[:, past], forward[:, past], quoting))
        else:
            tables.append(_risk_minimising_legs(returns[:, past], forward[:, past])[..., :-1])
    rows = _rows(_holdings(unhedged), months=forwards.index[window:])
    return pd.DataFrame(np.stack(tables).reshape(len(rows), -1), index=rows, columns=col.CURRENCIES)


def _holdings(unhedged: pd.DataFrame) -> list[str]:
    """The holdings of ``unhedged`` (its second column level), in their order."""
    return list(unhedged.columns.unique(1))


def _rows(holdings: list[str], months: pd.Index | None = None) -> pd.MultiIndex:
    """One row per (holding, investor), or per (month, holding, investor) with ``months``."""
    if months is None:
        return pd.MultiIndex.from_product([holdings, col.CURRENCIES], names=[col.HOLDING, "investor"])
    return pd.MultiIndex.from_product([months, holdings, col.CURRENCIES], names=["month", col.HOLDING, "investor"])


def _arrays(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """``unhedged`` as (investor, month, holding) and ``forwards`` as (investor, month, short
    currency), as plain arrays: the fits below run once per month in the walk-forward test, where
    pandas indexing would cost more than the regressions."""
    holdings = _holdings(unhedged)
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
    investors, _, holdings = returns.shape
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
