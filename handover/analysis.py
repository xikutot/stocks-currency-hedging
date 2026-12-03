import itertools
import numpy as np
import pandas as pd
from prep import load, monthly_blocks, CUR, MKT, DENOM

import sys
from prep import bond_levels_usd
stocks, cash, fx = load('/home/claude/data/raw.csv')
ASSET = sys.argv[1] if len(sys.argv) > 1 else 'stocks'
if ASSET == 'bonds':
    levels, r_local = bond_levels_usd('/home/claude/data/bonds.csv', stocks, fx)
    print('bond local returns, annualised mean / vol:')
    print(pd.DataFrame({'mean': r_local.mean() * 12, 'vol': r_local.std() * np.sqrt(12)}).round(3).T.to_string())
else:
    levels = stocks
U, F, RF = monthly_blocks(levels, cash, fx)
rng = np.random.default_rng(0)
A = np.sqrt(12)


def sharpe(e):
    return e.mean() / e.std(ddof=1) * A


def maxdd(e_total):
    w = (1 + e_total).cumprod()
    return (w / w.cummax() - 1).min()


def ols_nw(y, X, lags=6):
    """OLS with intercept and Newey-West t-stats. Returns coefs (without intercept), t-stats."""
    X1 = np.column_stack([np.ones(len(X)), X])
    b = np.linalg.lstsq(X1, y, rcond=None)[0]
    u = y - X1 @ b
    XtXi = np.linalg.inv(X1.T @ X1)
    S = (X1 * u[:, None]).T @ (X1 * u[:, None])
    for l in range(1, lags + 1):
        w = 1 - l / (lags + 1)
        G = (X1[l:] * u[l:, None]).T @ (X1[:-l] * u[:-l, None])
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    se = np.sqrt(np.diag(V))
    return b[1:], (b / se)[1:]


def block_boot_idx(n, block=12):
    starts = rng.integers(0, n, size=int(np.ceil(n / block)))
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n


def section(t):
    print('\n' + '=' * 100 + '\n' + t + '\n' + '=' * 100)


# ---------------------------------------------------------------------------
section('A. Equal-weight portfolio (monthly rebalanced), denomination hedge vs none. Annualised.')
rows = []
for c in CUR:
    un = U[c].mean(axis=1)
    ov = F[c][[DENOM[m] for m in MKT]].mean(axis=1)      # 1/6 short each denomination
    ov_dm = ov - ov.mean()                               # same overlay, mean set to 0
    rf = RF[c]
    rows.append({
        'base': c,
        'ret_un': (un - rf).mean() * 12, 'ret_h': (un + ov - rf).mean() * 12,
        'overlay_ret': ov.mean() * 12,
        'vol_un': un.std() * A, 'vol_h': (un + ov).std() * A,
        'SR_un': sharpe(un - rf), 'SR_h': sharpe(un + ov - rf),
        'SR_h_overlay_mean0': sharpe(un + ov_dm - rf),
        'MDD_un': maxdd(un), 'MDD_h': maxdd(un + ov),
    })
print(pd.DataFrame(rows).set_index('base').round(3).to_string())

# ---------------------------------------------------------------------------
section('B. Same, by subperiod')
for lo, hi in [('2002', '2013'), ('2014', '2025')]:
    rows = []
    for c in CUR:
        un = U[c].mean(axis=1)[lo:hi]
        ov = F[c][[DENOM[m] for m in MKT]].mean(axis=1)[lo:hi]
        rf = RF[c][lo:hi]
        rows.append({'base': c, 'vol_un': un.std() * A, 'vol_h': (un + ov).std() * A,
                     'SR_un': sharpe(un - rf), 'SR_h': sharpe(un + ov - rf),
                     'SR_h_overlay_mean0': sharpe(un + ov - ov.mean() - rf),
                     'overlay_ret': ov.mean() * 12})
    print(f'\n{lo}-{hi}')
    print(pd.DataFrame(rows).set_index('base').round(3).to_string())

# ---------------------------------------------------------------------------
section('C. Block bootstrap (12-month blocks, 10k draws) of hedged-minus-unhedged portfolio')
rows = []
n = len(RF)
idxs = [block_boot_idx(n) for _ in range(10000)]
for c in CUR:
    un = (U[c].mean(axis=1)).to_numpy()
    ov = F[c][[DENOM[m] for m in MKT]].mean(axis=1).to_numpy()
    rf = RF[c].to_numpy()
    dSR, dvol = [], []
    for ix in idxs:
        a, b = un[ix] - rf[ix], un[ix] + ov[ix] - rf[ix]
        dSR.append((b.mean() / b.std(ddof=1) - a.mean() / a.std(ddof=1)) * A)
        dvol.append((b.std() - a.std()) * A)
    dSR, dvol = np.array(dSR), np.array(dvol)
    rows.append({'base': c,
                 'dSR_5%': np.percentile(dSR, 5), 'dSR_50%': np.median(dSR), 'dSR_95%': np.percentile(dSR, 95),
                 'P(dSR>0)': (dSR > 0).mean(),
                 'dVol_5%': np.percentile(dvol, 5), 'dVol_95%': np.percentile(dvol, 95),
                 'P(dVol<0)': (dvol < 0).mean()})
print(pd.DataFrame(rows).set_index('base').round(3).to_string())

# ---------------------------------------------------------------------------
section('D. Placebo: every assignment of the 6 indices to the 6 hedge currencies (6^6 = 46656 per base).\n'
        '   Rank of the denomination assignment (1 = best) and percentile.')
assign = np.array(list(itertools.product(range(6), repeat=6)))     # (46656, 6)
W = np.zeros((len(assign), 6))
for j in range(6):
    np.add.at(W, (np.arange(len(assign)), assign[:, j]), 1 / 6)
denom_row = np.where((assign == np.arange(6)).all(axis=1))[0][0]
none_rows = {c: np.where((assign == CUR.index(c)).all(axis=1))[0][0] for c in CUR}
rows = []
for c in CUR:
    un = U[c].mean(axis=1).to_numpy()
    rf = RF[c].to_numpy()
    Fm = F[c][CUR].to_numpy()                       # (T, 6) columns in CUR order
    tot = un[None, :] + W @ Fm.T                    # (46656, T)
    ex = tot - rf[None, :]
    vol = tot.std(axis=1) * A
    sr = ex.mean(axis=1) / ex.std(axis=1, ddof=1) * A
    ov = W @ Fm.T
    tot0 = un[None, :] + ov - ov.mean(axis=1, keepdims=True)
    ex0 = tot0 - rf[None, :]
    sr0 = ex0.mean(axis=1) / ex0.std(axis=1, ddof=1) * A
    d, z = denom_row, none_rows[c]

    def rank(v, i, high=True):
        r = (v > v[i]).sum() + 1 if high else (v < v[i]).sum() + 1
        return f'{r} ({100 * (r - 1) / len(v):.1f}%)'
    best = np.argmin(vol)
    rows.append({'base': c,
                 'vol rank denom': rank(vol, d, high=False), 'vol rank none': rank(vol, z, high=False),
                 'SR rank denom': rank(sr, d), 'SR rank none': rank(sr, z),
                 'SR(mean0) rank denom': rank(sr0, d),
                 'min-vol assignment (#idx per ccy ' + '/'.join(CUR) + ')':
                     '/'.join(str(int(round(x * 6))) for x in W[best])})
print(pd.DataFrame(rows).set_index('base').to_string())

# ---------------------------------------------------------------------------
section('E. Per index: which single currency, shorted forward against the base, reduces volatility most?\n'
        '   Entry = rank of the denomination currency among the 6 choices (1 = best; choosing base = no hedge)')
tab = pd.DataFrame(index=MKT, columns=CUR, dtype=object)
best_tab = pd.DataFrame(index=MKT, columns=CUR, dtype=object)
for c in CUR:
    for m in MKT:
        vols = {x: (U[c][m] + F[c][x]).std() for x in CUR}
        order = sorted(vols, key=vols.get)
        tab.loc[m, c] = order.index(DENOM[m]) + 1
        best_tab.loc[m, c] = order[0]
print('rank of denomination currency (rows = index, cols = base):')
print(tab.to_string())
print('\nbest single hedge currency:')
print(best_tab.to_string())

# ---------------------------------------------------------------------------
section('F. Minimum-variance forward positions (regression, Newey-West t in brackets).\n'
        '   Position in "short x / long base" forwards per 1 unit of the holding. Denomination hedge = 1 on own ccy, 0 elsewhere.')
for c in CUR:
    xs = [x for x in CUR if x != c]
    X = F[c][xs].to_numpy()
    print(f'\nbase {c}:   ' + '   '.join(f'{x:>13}' for x in xs))
    for m in MKT + ['PORTFOLIO']:
        y = (U[c].mean(axis=1) if m == 'PORTFOLIO' else U[c][m]).to_numpy()
        b, t = ols_nw(y, X)
        pos = -b
        cells = '   '.join(f'{p:6.2f} [{-tt:5.1f}]' for p, tt in zip(pos, t))
        tag = f'{m:>9} ({DENOM.get(m, "1/6 each")})'
        print(f'{tag:>20}: {cells}')
