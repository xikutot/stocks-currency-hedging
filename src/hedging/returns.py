import math

import pandas as pd

from hedging import columns as col


def unhedged_returns(sources: pd.DataFrame) -> pd.DataFrame:
    """Monthly return of each market's stock index counted in each investor currency."""
    growth = _growth(sources)
    return pd.concat(
        {investor: growth["stocks"].mul(growth["fx"][investor], axis=0) - 1 for investor in col.CURRENCIES},
        axis=1,
        names=["investor", "market"],
    )


def forward_returns(sources: pd.DataFrame) -> pd.DataFrame:
    """Monthly P&L per unit of notional of a one-month forward, long the investor
    currency and short another, priced by covered interest parity."""
    growth = _growth(sources)
    cash, fx = growth["cash"], growth["fx"]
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


def denomination_hedged_returns(unhedged: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Unhedged returns plus the forward that shorts each market's denomination currency."""
    shorts = [(investor, col.DENOMINATION[market]) for investor, market in unhedged.columns]
    return unhedged + forwards[shorts].set_axis(unhedged.columns, axis=1)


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


def _growth(sources: pd.DataFrame) -> pd.DataFrame:
    return (sources / sources.shift(1)).iloc[1:]
