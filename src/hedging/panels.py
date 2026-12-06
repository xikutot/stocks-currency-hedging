import pandas as pd

from hedging import columns as col
from hedging import sources as src


def processed_sources() -> pd.DataFrame:
    """Stock, 10-year government bond and commodity levels in USD, cash indices and exchange rates
    in currency per USD, on the MSCI month-end dates where every series has a value."""
    stocks = src.read_msci()
    month_ends = stocks.index
    cash = pd.DataFrame({
        currency: _cash_index(src.read_fred(series_id))
        for currency, series_id in src.FRED_SERIES[src.INTEREST_RATE].items()
    })
    fx = pd.DataFrame({
        currency: _interpolate_daily(_per_usd(series_id))
        for currency, series_id in src.FRED_SERIES[src.EXCHANGE_RATE].dropna().items()
    }).reindex(columns=col.CURRENCIES, fill_value=1.0).reindex(month_ends)
    yields = {
        currency: _interpolate_daily(src.read_fred(series_id)).reindex(month_ends)
        for currency, series_id in src.FRED_SERIES[src.BOND_YIELD].items()
    }
    bonds = pd.DataFrame({
        market: _bond_index(yields[col.DENOMINATION[market]]) / fx[col.DENOMINATION[market]]
        for market in col.MARKETS
    })
    # Daily prices are read at the month-end; monthly averages dated the 1st are interpolated to it
    # like the yields.
    commodities = pd.DataFrame({
        name: _interpolate_daily(src.read_fred(series_id)).reindex(month_ends)
        for name, series_id in src.COMMODITY_SERIES[src.FRED_ID].items()
    })

    levels = pd.concat(
        {
            col.STOCKS: stocks, col.BONDS: bonds, col.COMMODITIES: commodities,
            col.CASH: cash.reindex(month_ends), col.FX: fx,
        },
        axis=1,
    ).dropna()
    levels[col.CASH] = levels[col.CASH] / levels[col.CASH].iloc[0]
    return levels


def _interpolate_daily(series: pd.Series) -> pd.Series:
    return series.resample("D").interpolate()


def _cash_index(annual_rate_pct: pd.Series) -> pd.Series:
    """Growth of one unit held at the rate, compounded daily."""
    return ((1 + _interpolate_daily(annual_rate_pct) / 100) ** (1 / 365)).cumprod()


def _bond_index(month_end_yield_pct: pd.Series) -> pd.Series:
    """Growth of one unit held in a 10-year par bond with annual coupons, bought at each
    month-end's yield and sold a month later at the next month-end's yield with ten years
    less a month to run, plus a month of coupon."""
    bought, sold = month_end_yield_pct.shift(1) / 100, month_end_yield_pct / 100
    years_left = 10 - 1 / 12
    discount = (1 + sold) ** -years_left
    annuity = ((1 - discount) / sold).where(sold != 0, years_left)
    return (bought * annuity + discount + bought / 12).cumprod()


def _per_usd(series_id: str) -> pd.Series:
    rate = src.read_fred(series_id)
    return 1 / rate if series_id in src.USD_PER_UNIT else rate
