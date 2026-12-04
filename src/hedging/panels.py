import pandas as pd

from hedging import columns as col
from hedging import sources as src


def processed_sources() -> pd.DataFrame:
    """Stock levels in USD, cash indices and exchange rates in currency per USD,
    on the MSCI month-end dates where every series has a value."""
    stocks = src.read_msci()
    cash = pd.DataFrame({
        currency: _cash_index(src.read_fred(series_id))
        for currency, series_id in src.FRED_SERIES["3M interbank rate"].items()
    })
    fx = pd.DataFrame({
        currency: _interpolate_daily(_per_usd(series_id))
        for currency, series_id in src.FRED_SERIES["Exchange rate"].dropna().items()
    }).reindex(columns=col.CURRENCIES, fill_value=1.0)

    levels = pd.concat(
        {"stocks": stocks, "cash": cash.reindex(stocks.index), "fx": fx.reindex(stocks.index)},
        axis=1,
    ).dropna()
    levels["cash"] = levels["cash"] / levels["cash"].iloc[0]
    return levels


def _interpolate_daily(series: pd.Series) -> pd.Series:
    return series.resample("D").interpolate()


def _cash_index(annual_rate_pct: pd.Series) -> pd.Series:
    """Growth of one unit held at the rate, compounded daily."""
    return ((1 + _interpolate_daily(annual_rate_pct) / 100) ** (1 / 365)).cumprod()


def _per_usd(series_id: str) -> pd.Series:
    rate = src.read_fred(series_id)
    return 1 / rate if series_id in src.USD_PER_UNIT else rate
