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
    holdings = unhedged.columns.unique(1)
    holding = unhedged.columns.names[1]
    hedges = {}
    for investor in col.CURRENCIES:
        others = [x for x in col.CURRENCIES if x != investor]
        regressors = np.column_stack([np.ones(len(forwards)), forwards[investor][others]])
        returns = unhedged[investor][holdings]
        coefficients = np.linalg.lstsq(regressors, returns, rcond=None)[0]
        residuals = returns - regressors @ coefficients
        legs = pd.DataFrame(coefficients[1:].T, index=holdings, columns=others)
        legs[investor] = -legs.sum(axis=1)
        legs[col.R2] = 1 - residuals.var() / returns.var()
        hedges[investor] = legs[[*col.CURRENCIES, col.R2]]
    by_investor = pd.concat(hedges, names=["investor", holding])
    return by_investor.reorder_levels([holding, "investor"]).reindex(
        pd.MultiIndex.from_product([holdings, col.CURRENCIES], names=[holding, "investor"])
    )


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


def denomination_against_risk_minimising(sets: dict[str, pd.DataFrame], forwards: pd.DataFrame) -> pd.DataFrame:
    """Share of the variance removed by the denomination hedge and by the risk-minimising hedge for
    each holding of each set of unhedged returns (investor as first column level), one row per (set,
    holding, investor) in the order given. The risk-minimising share is its R², measured on the
    sample it was fitted to."""
    tables = {}
    for name, unhedged in sets.items():
        holdings = list(unhedged.columns.unique(1))
        hedges = {
            col.DENOMINATION_HEDGE: denomination_hedges(holdings),
            col.RISK_MINIMISING_HEDGE: optimal_hedges(unhedged, forwards),
        }
        removed = pd.DataFrame({
            label: variance_removed(unhedged, hedge_returns(hedge, forwards)) for label, hedge in hedges.items()
        })
        rows = pd.MultiIndex.from_product([holdings, col.CURRENCIES], names=[unhedged.columns.names[1], "investor"])
        tables[name] = removed.swaplevel().reindex(rows)
    return pd.concat(tables, names=["set"])


def comparison_summary(comparison: pd.DataFrame) -> pd.DataFrame:
    """Per set (first index level of ``comparison``): the median share of variance removed by each
    hedge, the median by which the risk-minimising hedge removes more ("difference"), and the share of
    holdings and investors for whom the denomination hedge adds variance ("adds variance")."""
    by_set = comparison.groupby(level=0, sort=False)
    gap = comparison[col.RISK_MINIMISING_HEDGE] - comparison[col.DENOMINATION_HEDGE]
    return pd.DataFrame({
        col.DENOMINATION_HEDGE: by_set[col.DENOMINATION_HEDGE].median(),
        col.RISK_MINIMISING_HEDGE: by_set[col.RISK_MINIMISING_HEDGE].median(),
        "difference": gap.groupby(level=0, sort=False).median(),
        "adds variance": comparison[col.DENOMINATION_HEDGE].lt(0).groupby(level=0, sort=False).mean(),
    })
