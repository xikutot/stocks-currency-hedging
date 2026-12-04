"""Compare hedged-portfolio wealth under different constructions, per investor currency c.

(a) notebook:  geometric mean of index levels, quanto hedge (local value x cash_c/cash_x)
(b) monthly rebalanced portfolio, quanto hedge
(c) monthly rebalanced portfolio, 1-month forward priced with the 3M rate (current model)
(d) monthly rebalanced portfolio, layered 3-month forwards: each contract priced at entry with
    the 3M rates and settled at expiry against spot; P&L reinvested when it settles.
    Phased in over the first 3 months; open contracts at the end are marked with 3M rates.
"""
import numpy as np
import pandas as pd
from prep import load, monthly_blocks, CUR, MKT, DENOM, RATE_COLS

RAW = '/home/claude/data/raw.csv'
stocks, cash, fx = load(RAW)
U, F, RF = monthly_blocks(stocks, cash, fx)
idx = stocks.index
T = len(idx) - 1
years = T / 12

# 3M rate levels (annual, decimal) at the month-end dates, interpolated like the notebook
raw = pd.read_csv(RAW, index_col=0, parse_dates=True)
rate = pd.DataFrame({cur: raw[col].dropna().resample('D').interpolate('linear')[idx] / 100
                     for col, cur in RATE_COLS.items()})
fx_raw = load.__globals__['pd']  # noqa (just to keep imports obvious)

# spot "currency per USD", not normalised
s_raw = {}
for col, cur, inv in [('DEXUSEU', 'eur', True), ('DEXJPUS', 'jpy', False), ('DEXUSUK', 'gbp', True),
                      ('DEXCAUS', 'cad', False), ('DEXSZUS', 'chf', False)]:
    s = raw[col].dropna()
    s = 1 / s if inv else s
    s_raw[cur] = s.resample('D').interpolate('linear')[idx]
s_raw['usd'] = pd.Series(1.0, index=idx)
per_usd = pd.DataFrame(s_raw)

# stock returns counted in USD (to be converted per base)
rs_usd = stocks.pct_change().iloc[1:]


def cagr(w_end):
    return w_end ** (1 / years) - 1


rows = []
for c in CUR:
    un = U[c]                                   # (T, 6) monthly returns counted in c
    fwd = F[c][[DENOM[m] for m in MKT]]         # 1M-forward model, per index
    # (a) notebook: geometric mean of quanto-hedged index levels
    q = (1 + un).to_numpy() * (1 + (cash[c].values[1:, None] / cash[c].values[:-1, None])
                               / (cash[[DENOM[m] for m in MKT]].values[1:] / cash[[DENOM[m] for m in MKT]].values[:-1])
                               / ((fx[c].values[1:, None] / fx[[DENOM[m] for m in MKT]].values[1:])
                                  / (fx[c].values[:-1, None] / fx[[DENOM[m] for m in MKT]].values[:-1])) - 1)
    a = np.exp(np.log(q).mean(axis=1)).prod()
    # (b) rebalanced, quanto hedge
    b = q.mean(axis=1).prod()
    # (c) rebalanced, 1M forward model
    cc = (1 + un.to_numpy() + fwd.to_numpy()).mean(axis=1).prod()

    # (d) layered 3M forwards
    c_per_x = per_usd[c].to_numpy()[:, None] / per_usd[[DENOM[m] for m in MKT]].to_numpy()   # (T+1, 6)
    rc = rate[c].to_numpy()
    rx = rate[[DENOM[m] for m in MKT]].to_numpy()
    fwd3 = c_per_x * ((1 + rc[:, None]) / (1 + rx)) ** 0.25        # 3M forward price, c per x
    V = 1.0
    open_q = {}                                                       # entry month -> (Q per idx, F per idx)
    for t in range(T + 1):
        if t > 0:
            V *= 1 + un.iloc[t - 1].mean()                            # stocks, rebalanced monthly
            if t - 3 in open_q:                                       # settle expiring contracts
                Q, Fp = open_q.pop(t - 3)
                V += np.sum(Q * (Fp - c_per_x[t]))
        if t == T:
            break
        H = (V / 6) / c_per_x[t]                                      # target short, units of x
        E = sum(Q for Q, _ in open_q.values()) if open_q else np.zeros(6)
        target = H * min(t + 1, 3) / 3                                # phase in over 3 months
        open_q[t] = (target - E, fwd3[t])
    # mark remaining open contracts with 3M-rate forwards for the remaining time
    for t0, (Q, Fp) in open_q.items():
        k = t0 + 3 - T                                                # months left
        f_now = c_per_x[T] * ((1 + rc[T]) / (1 + rx[T])) ** (k / 12)
        V += np.sum(Q * (Fp - f_now)) / (1 + rc[T]) ** (k / 12)
    d = V
    rows.append({'base': c, '(a) notebook': cagr(a), '(b) rebal+quanto': cagr(b),
                 '(c) rebal+1M fwd': cagr(cc), '(d) rebal+layered 3M': cagr(d)})

out = pd.DataFrame(rows).set_index('base') * 100
print('Hedged equal-weight portfolio, CAGR % p.a., 2002-05 to 2025-10')
print(out.round(3).to_string())
print('\nDifferences vs (d), percentage points p.a.')
print(out.sub(out['(d) rebal+layered 3M'], axis=0).drop(columns='(d) rebal+layered 3M').round(3).to_string())
