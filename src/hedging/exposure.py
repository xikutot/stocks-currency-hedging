import numpy as np
import pandas as pd

from hedging import columns as col


def investor_hedges(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Each investor's risk-minimising hedge per market, as the currency exposure it enters:
    the opposite of the forward combination that best explains the market's return counted in
    the investor's currency. Positive buys the currency forward, negative sells it; each row
    sums to zero."""
    hedges = {}
    for investor in col.CURRENCIES:
        others = [x for x in col.CURRENCIES if x != investor]
        regressors = np.column_stack([np.ones(len(forwards)), forwards[investor][others]])
        slopes = np.linalg.lstsq(regressors, unhedged[investor][col.MARKETS], rcond=None)[0][1:]
        legs = pd.DataFrame(slopes.T, index=col.MARKETS, columns=others)
        legs[investor] = -legs.sum(axis=1)
        hedges[investor] = legs[col.CURRENCIES]
    by_investor = pd.concat(hedges, names=["investor", "market"])
    return by_investor.reorder_levels(["market", "investor"]).reindex(
        pd.MultiIndex.from_product([col.MARKETS, col.CURRENCIES], names=["market", "investor"])
    )
