import math

import numpy as np
import pandas as pd

from hedging import columns as col


def local_returns(sources: pd.DataFrame, asset: str) -> pd.DataFrame:
    """Monthly return of each market in ``asset`` (col.STOCKS, col.BONDS or col.COMMODITIES) in its
    quoting currency."""
    growth = monthly_growth(sources)
    return pd.DataFrame({
        market: growth[asset][market] * growth[col.FX][col.DENOMINATION[market]] - 1
        for market in sources[asset].columns
    })


def unhedged_returns(local: pd.DataFrame, sources: pd.DataFrame, quoting: str | None = None) -> pd.DataFrame:
    """Each holding's ``local`` return counted in each investor currency, converted at the same
    month's exchange rates. ``local`` is in each market's quoting currency, or in ``quoting`` for
    every holding when it is given."""
    fx = monthly_growth(sources)[col.FX]
    currencies = [quoting or col.DENOMINATION[market] for market in local.columns]
    quoted = fx[currencies].set_axis(local.columns, axis=1)
    return pd.concat(
        {investor: (1 + local).mul(fx[investor], axis=0).div(quoted) - 1 for investor in col.CURRENCIES},
        axis=1,
        names=["investor", col.HOLDING],
    )


def forward_returns(sources: pd.DataFrame) -> pd.DataFrame:
    """Monthly P&L per unit of notional of a one-month forward, long the investor
    currency and short another, priced by covered interest parity."""
    growth = monthly_growth(sources)
    cash, fx = growth[col.CASH], growth[col.FX]
    return pd.concat(
        {
            investor: pd.DataFrame({
                short: cash[investor] / cash[short] - fx[investor] / fx[short]
                for short in col.CURRENCIES
            })
            for investor in col.CURRENCIES
        },
        axis=1,
        names=["investor", "short"],
    )


def forward_mean_returns(forwards: pd.DataFrame) -> pd.DataFrame:
    """Annualised mean return of each forward, long one currency and short a later one in
    CURRENCIES, with its standard error (annualised volatility over the square root of years)."""
    years = len(forwards) / 12
    rows = {}
    for i, long in enumerate(col.CURRENCIES):
        for short in col.CURRENCIES[i + 1:]:
            f = forwards[long, short]
            mean, error = f.mean() * 12 * 100, f.std() * math.sqrt(12) / math.sqrt(years) * 100
            rows[f"{long}/{short}"] = {"mean %/yr": mean, "standard error %/yr": error, "t": mean / error}
    return pd.DataFrame.from_dict(rows, orient="index")


def annualised_volatility(returns: pd.DataFrame) -> pd.Series:
    """Annualised standard deviation of each column's monthly returns."""
    return returns.std() * math.sqrt(12)


def circularly_shifted(returns: pd.DataFrame, months: int) -> pd.DataFrame:
    """``returns`` with every row moved ``months`` rows later, the last rows wrapping round
    to the start; each column keeps its values, only their dates change."""
    return pd.DataFrame(np.roll(returns.to_numpy(), months, axis=0), index=returns.index, columns=returns.columns)


def monthly_growth(sources: pd.DataFrame) -> pd.DataFrame:
    """Each column of ``sources`` divided by its value a month earlier, from the second month on."""
    return (sources / sources.shift(1)).iloc[1:]
