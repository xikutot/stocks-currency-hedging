"""Rebuild the notebook's cleaned data and monthly return building blocks."""
import pandas as pd
import numpy as np

CUR = ['usd', 'eur', 'jpy', 'gbp', 'cad', 'chf']
MKT = ['us', 'ez', 'jp', 'uk', 'ca', 'ch']
DENOM = dict(zip(MKT, CUR))
STOCK_COLS = dict(zip([
    'USA Standard (Large+Mid Cap)', 'EMU Standard (Large+Mid Cap)',
    'JAPAN Standard (Large+Mid Cap)', 'UNITED KINGDOM Standard (Large+Mid Cap)',
    'CANADA Standard (Large+Mid Cap)', 'SWITZERLAND Standard (Large+Mid Cap)'], MKT))
RATE_COLS = dict(zip(['IR3TIB01USM156N', 'IR3TIB01EZM156N', 'IR3TIB01JPM156N',
                      'IR3TIB01GBM156N', 'IR3TIB01CAM156N', 'IR3TIB01CHM156N'], CUR))
FX_COLS = {'DEXUSEU': 'eur', 'DEXJPUS': 'jpy', 'DEXUSUK': 'gbp', 'DEXCAUS': 'cad', 'DEXSZUS': 'chf'}
FX_INVERT = {'DEXUSEU', 'DEXUSUK'}  # quoted USD per unit -> make "currency per USD"


def load(path):
    raw = pd.read_csv(path, index_col=0, parse_dates=True)
    series = {c: raw[c].dropna() for c in raw.columns}

    # Same boundaries as the notebook: latest start / earliest end over all series
    lo = max(s.index.min() for s in series.values())
    hi = min(s.index.max() for s in series.values())

    stocks = raw[list(STOCK_COLS)].dropna().rename(columns=STOCK_COLS)[lo:hi]
    idx = stocks.index

    cash = {}
    for col, cur in RATE_COLS.items():
        daily = 1 + series[col].resample('D').interpolate('linear') / 100
        tr = (daily ** (1 / 365)).cumprod()
        cash[cur] = tr[lo:hi][idx]
    cash = pd.DataFrame(cash)

    fx = {'usd': pd.Series(1.0, index=idx)}  # currency per USD
    for col, cur in FX_COLS.items():
        s = series[col]
        if col in FX_INVERT:
            s = 1 / s
        fx[cur] = s.resample('D').interpolate('linear')[lo:hi][idx]
    fx = pd.DataFrame(fx)

    return stocks / stocks.iloc[0], cash / cash.iloc[0], fx / fx.iloc[0]


def monthly_blocks(stocks, cash, fx):
    """Monthly simple returns.

    unhedged[c][m] : return of market m's index counted in currency c
    fwd[c][x]      : P&L of a 1-month forward, short x / long c, per unit of c notional
                     (zero when x == c)
    rf[c]          : cash return of c
    """
    rs = stocks.pct_change().iloc[1:]
    gc = (cash / cash.shift(1)).iloc[1:]
    gfx = (fx / fx.shift(1)).iloc[1:]           # growth of "c per USD"
    unhedged, fwd = {}, {}
    for c in CUR:
        unhedged[c] = ((1 + rs).mul(gfx[c], axis=0) - 1)
        f = {}
        for x in CUR:
            g_c_per_x = gfx[c] / gfx[x]            # growth of "c per x"
            # short (1 unit of c notional worth of) x forward at the CIP forward rate:
            # P&L / notional = (F0 - S1) / S0 = cash_c growth / cash_x growth - (c per x growth)
            f[x] = gc[c] / gc[x] - g_c_per_x
        fwd[c] = pd.DataFrame(f)
    rf = gc - 1
    return unhedged, fwd, rf


BOND_COLS = dict(zip(['IRLTLT01USM156N', 'IRLTLT01EZM156N', 'IRLTLT01JPM156N',
                      'IRLTLT01GBM156N', 'IRLTLT01CAM156N', 'IRLTLT01CHM156N'], MKT))


def bond_levels_usd(path, stocks, fx, maturity=10.0):
    """10y constant-maturity par-bond total-return index per market, counted in USD,
    on the same month-end dates as the stock data.

    Monthly yields are OECD monthly averages; each is used as that month's end-of-month
    yield. Each month: buy a 10y par bond at last month's yield, reprice it one month
    later at this month's yield (annual coupons), plus one month of coupon income.
    """
    y = pd.read_csv(path, index_col=0, parse_dates=True).rename(columns=BOND_COLS)[MKT] / 100
    y.index = y.index.to_period('M')
    y = y.reindex(stocks.index.to_period('M'))
    y.index = stocks.index

    n = maturity - 1 / 12
    y0, y1 = y.shift(1), y
    disc = (1 + y1) ** -n
    annuity = np.where(np.abs(y1) < 1e-8, n, (1 - disc) / y1.where(np.abs(y1) >= 1e-8, 1))
    price = y0 * annuity + disc
    r_local = (price - 1 + y0 / 12).iloc[1:]

    usd_per_local = 1 / fx[[DENOM[m] for m in MKT]]
    usd_per_local.columns = MKT
    g = (usd_per_local / usd_per_local.shift(1)).iloc[1:]
    r_usd = (1 + r_local) * g - 1
    lv = (1 + r_usd).cumprod()
    lv.loc[stocks.index[0]] = 1.0
    return lv.sort_index(), r_local
