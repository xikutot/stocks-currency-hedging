"""Series least explained by currencies.

Implements the problems and the certificates in notebooks/texts/least_explained.md; "step n" refers
to its proof. Every public function solves one of those problems or reports what the proof
establishes about it. A change here must keep to that text.
"""

import math
from dataclasses import dataclass
from typing import cast

import cvxpy as cp
import numpy as np
import pandas as pd
from scipy.linalg import null_space
from scipy.optimize import minimize, nnls

from hedging import columns as col
from hedging import returns as ret

# The constructed series are counted in USD (see the problem statement).
_BASE = "USD"


@dataclass(frozen=True)
class Solution:
    """A constructed series and the certificate its problem needs (NaN where the proof gives none):
    for an end, a lower bound on the largest volatility of any series under the same R^2 condition;
    for a capped series, a lower bound on the largest R^2 of any series within the cap."""

    series: pd.Series  # monthly log returns, counted in USD, summing to zero
    volatility_bound: float
    r2_bound: float


def least_volatile(sources: pd.DataFrame, forwards: pd.DataFrame) -> Solution:
    """The series minimising the largest annualised volatility over investor currencies, whatever its
    R^2, found by a convex solver, with the lower bound on the volatility of any series (step 2)."""
    forms = _setup(sources, forwards)
    y = _convex(forms, forwards.index, zero_r2=False, name="least volatile")
    return Solution(y, _volatility_lower_bound(forms, np.exp(y.to_numpy()), None), math.nan)


def unexplained(sources: pd.DataFrame, forwards: pd.DataFrame) -> Solution:
    """The series minimising the largest annualised volatility over investor currencies subject to
    R^2 being zero in every investor currency, found by a convex solver, with the lower bound on the
    volatility of any series with R^2 = 0 (step 2)."""
    forms = _setup(sources, forwards)
    y = _convex(forms, forwards.index, zero_r2=True, name="unexplained")
    return Solution(y, _volatility_lower_bound(forms, np.exp(y.to_numpy()), 0.0), math.nan)


def capped(sources: pd.DataFrame, forwards: pd.DataFrame, max_volatility: float) -> Solution:
    """The series minimising the largest R^2 over investor currencies subject to the largest
    annualised volatility over investor currencies being at most ``max_volatility``, found by a local
    optimiser from the least volatile series, with the lower bound on the largest R^2 of any series
    within the cap (step 3)."""
    forms = _setup(sources, forwards)
    start = _convex(forms, forwards.index, zero_r2=False, name="start").to_numpy()
    y = _capped(forms, max_volatility, start)
    series = pd.Series(y, index=forwards.index, name="capped")
    return Solution(series, math.nan, _capped_r2_bound(forms, y, max_volatility))


def frontier(
    lowest: Solution, highest: Solution, sources: pd.DataFrame, forwards: pd.DataFrame, points: int = 6
) -> pd.DataFrame:
    """Largest R^2, largest annualised volatility and R^2 lower bound of capped series at ``points``
    caps spaced evenly on a log scale strictly between the largest volatilities of ``lowest`` and
    ``highest``, one row per cap."""
    forms = _setup(sources, forwards)
    start = lowest.series.to_numpy()
    ends = [max(_measure(forms, end.series.to_numpy())[1].values()) for end in (lowest, highest)]
    rows = {}
    for cap in np.geomspace(ends[0], ends[1], points + 2)[1:-1]:
        y = _capped(forms, cap, start)
        r2, volatility = _measure(forms, y)
        rows[cap] = {
            col.R2: max(r2.values()),
            col.VOLATILITY: max(volatility.values()),
            col.R2_BOUND: _capped_r2_bound(forms, y, cap),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("cap")


def summary(solutions: dict[str, Solution], sources: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """For each solution, its R^2 and annualised volatility in each investor currency, the largest of
    each, and beside the largest its certificate (NaN where the proof gives none); one row per
    (series, measure)."""
    forms = _setup(sources, forwards)
    rows = {}
    for name, solution in solutions.items():
        r2, volatility = _measure(forms, solution.series.to_numpy())
        rows[(name, col.R2)] = {**r2, col.LARGEST: max(r2.values()), col.LARGEST_BOUND: solution.r2_bound}
        rows[(name, col.VOLATILITY)] = {
            **volatility, col.LARGEST: max(volatility.values()), col.LARGEST_BOUND: solution.volatility_bound
        }
    table = pd.DataFrame.from_dict(rows, orient="index").rename_axis(["series", "measure"])
    return table[[*col.CURRENCIES, col.LARGEST, col.LARGEST_BOUND]]


def largest_measures(unhedged: pd.DataFrame, sources: pd.DataFrame, forwards: pd.DataFrame) -> pd.DataFrame:
    """Largest R^2 and largest annualised volatility over investor currencies of each holding in
    ``unhedged`` (monthly returns, investor as first column level), measured like the constructed
    series: from the returns counted in USD, with their log returns shifted to sum to zero (step 1);
    one row per holding."""
    forms = _setup(sources, forwards)
    rows = {}
    for name, returns in unhedged[_BASE].items():
        r2, volatility = _measure(forms, np.log1p(returns.to_numpy()))
        rows[name] = {col.R2: max(r2.values()), col.VOLATILITY: max(volatility.values())}
    return pd.DataFrame.from_dict(rows, orient="index")


def counted(solutions: dict[str, Solution], sources: pd.DataFrame) -> pd.DataFrame:
    """Monthly returns of each solution's series, counted in each investor currency."""
    local = pd.DataFrame({name: np.expm1(solution.series) for name, solution in solutions.items()})
    return ret.unhedged_returns(local, sources, quoting=_BASE)


@dataclass(frozen=True)
class _Forms:
    # Counted in currency c, one unit grows by u * growth[c] in a month, with u = e^y; the variance
    # and the variance explained by c's forwards are then u' variance[c] u / (T - 1) and
    # u' explained[c] u / (T - 1).
    growth: dict[str, np.ndarray]
    hedges: dict[str, np.ndarray]       # each investor's forward returns, demeaned
    variance: dict[str, np.ndarray]
    explained: dict[str, np.ndarray]


def _setup(sources: pd.DataFrame, forwards: pd.DataFrame) -> _Forms:
    """The quadratic forms of step 1."""
    fx_growth = ret.monthly_growth(sources)[col.FX]
    growth = {c: fx_growth[c].to_numpy() for c in col.CURRENCIES}
    months = len(forwards)
    demean = np.eye(months) - 1 / months
    hedges, variance, explained = {}, {}, {}
    for c in col.CURRENCIES:
        h = forwards[c][[k for k in col.CURRENCIES if k != c]].to_numpy()
        hedges[c] = h - h.mean(axis=0)
        variance[c] = growth[c][:, None] * demean * growth[c]
        explained[c] = growth[c][:, None] * (hedges[c] @ np.linalg.pinv(hedges[c])) * growth[c]
    return _Forms(growth=growth, hedges=hedges, variance=variance, explained=explained)


def _convex(forms: _Forms, index: pd.Index, zero_r2: bool, name: str) -> pd.Series:
    """The least volatile y, if ``zero_r2`` among those whose R^2 is zero in every currency. In u,
    the counted return is linear, its variance a convex quadratic and R^2 = 0 linear; requiring
    sum(ln u) >= 0 instead of = 0 leaves the solution unchanged, since scaling u only scales the
    volatility."""
    months = len(index)
    u = cp.Variable(months)
    # Each currency's mean as a variable of its own keeps every deviation sparse in u; written as the
    # mean of the growth factors it would couple all months in each norm and make the solver far slower.
    means = cp.Variable(len(col.CURRENCIES))
    counted = {c: cp.multiply(forms.growth[c], u) for c in col.CURRENCIES}
    deviations = {c: counted[c] - means[i] for i, c in enumerate(col.CURRENCIES)}
    constraints = [cp.sum(cp.log(u)) >= 0]
    constraints += [cp.sum(counted[c]) == months * means[i] for i, c in enumerate(col.CURRENCIES)]
    if zero_r2:
        constraints += [forms.hedges[c].T @ cp.multiply(forms.growth[c], u) == 0 for c in col.CURRENCIES]
    objective = cp.Minimize(cp.max(cp.hstack([cp.norm(deviations[c]) for c in col.CURRENCIES])))
    # cvxpy types its comparison operators as returning bool; they return constraints.
    problem = cp.Problem(objective, cast(list[cp.Constraint], constraints))
    problem.solve(solver=cp.CLARABEL)
    if problem.status != cp.OPTIMAL:
        raise RuntimeError(f"{name}: {problem.status}")
    y = np.log(cast(np.ndarray, u.value))  # set by an optimal solve
    return pd.Series(y - y.mean(), index=index, name=name)


def _capped(forms: _Forms, max_volatility: float, start: np.ndarray) -> np.ndarray:
    """The y with the lowest largest R^2 over investor currencies whose largest annualised volatility
    is at most ``max_volatility``, found by SLSQP in log returns from ``start`` (the least volatile
    series). The problem is not convex, and the alternatives fail here: a semidefinite relaxation
    needs far more memory, the convex-concave procedure is correct but slow, and SLSQP in growth
    factors diverges. So a local optimiser finds the series and the bound of step 3 certifies it."""
    months = len(start)
    variance_cap = max_volatility**2 * (months - 1) / 12
    # x holds y and, last, the bound tau on every R^2: R^2_c <= tau  <=>  u'(tau N_c - M_c)u >= 0.
    constraints = [{"type": "eq", "fun": lambda x: x[:-1].sum(), "jac": lambda x: np.r_[np.ones(months), 0.0]}]
    for c in col.CURRENCIES:
        variance, explained = forms.variance[c], forms.explained[c]
        constraints.append({
            "type": "ineq",
            "fun": lambda x, N=variance, M=explained: x[-1] * _quadratic(N, x[:-1]) - _quadratic(M, x[:-1]),
            "jac": lambda x, N=variance, M=explained: np.r_[
                x[-1] * _quadratic_gradient(N, x[:-1]) - _quadratic_gradient(M, x[:-1]), _quadratic(N, x[:-1])
            ],
        })
        constraints.append({
            "type": "ineq",
            "fun": lambda x, N=variance: variance_cap - _quadratic(N, x[:-1]),
            "jac": lambda x, N=variance: np.r_[-_quadratic_gradient(N, x[:-1]), 0.0],
        })
    result = minimize(lambda x: x[-1], np.r_[start, max(_measure(forms, start)[0].values())], method="SLSQP",
                      jac=lambda x: np.r_[np.zeros(months), 1.0], constraints=constraints,
                      options={"maxiter": 3000, "ftol": 1e-15})
    # SLSQP often stops at this tolerance with "Positive directional derivative for linesearch" at a
    # point that is already optimal; the constraints are checked here and optimality by the bound.
    y = result.x[:-1] - result.x[:-1].mean()  # the zero sum, exactly
    if max(_volatility(forms, c, y) for c in col.CURRENCIES) > max_volatility * (1 + 1e-9):
        raise RuntimeError(f"capped series at {max_volatility:.4f} breaks its constraints: {result.message}")
    return y


def _measure(forms: _Forms, y: np.ndarray) -> tuple[dict[str, float], dict[str, float]]:
    """R^2 and annualised volatility in each investor currency; R^2 is 0 where the return in a
    currency does not vary (step 1)."""
    y = y - y.mean()
    r2 = {}
    for c in col.CURRENCIES:
        variance = _quadratic(forms.variance[c], y)
        r2[c] = _quadratic(forms.explained[c], y) / variance if variance > 0 else 0.0
    return r2, {c: _volatility(forms, c, y) for c in col.CURRENCIES}


def _capped_r2_bound(forms: _Forms, y: np.ndarray, max_volatility: float) -> float:
    """The R^2 lower bound of step 3 for a capped series, against the cap it actually meets: the
    given cap, or its own largest volatility where rounding puts it a hair above."""
    r2, volatility = _measure(forms, y)
    met = max(max_volatility, *volatility.values())
    return _r2_lower_bound(forms, np.exp(y - y.mean()), max(r2.values()), met)


def _volatility_lower_bound(forms: _Forms, u: np.ndarray, tau: float | None) -> float:
    """Lower bound on the largest annualised volatility of any u > 0 with sum(ln u) >= 0 whose largest
    R^2 is at most tau (any u if tau is None), with weights fitted at u (step 2)."""
    fit = _fit(forms, u, tau)
    return 0.0 if fit is None else _bound(forms, *fit, tau)


def _r2_lower_bound(forms: _Forms, u: np.ndarray, tau: float, cap: float) -> float:
    """A tau' <= tau such that no u > 0 with sum(ln u) >= 0 and largest annualised volatility at most
    ``cap`` has a largest R^2 at most tau': the bound at tau', with the weights fitted at tau,
    exceeds ``cap`` by a relative margin of 1e-10. NaN when no such tau' is found (step 3)."""
    fit = _fit(forms, u, tau)
    if fit is None:
        return math.nan
    # The bound is not monotone in tau', because the anchor u is optimal only at tau; step down from
    # tau in steps of 10^(1/4) and keep the first tau' that works. Any such tau' is valid.
    for delta in 10.0 ** np.arange(-15.0, 0.0, 0.25):
        if delta >= tau:
            break
        # The margin keeps rounding in the bound (about months * eps relative) from passing as an excess.
        if _bound(forms, *fit, tau - delta) > cap * (1 + 1e-10):
            return tau - delta
    return math.nan


def _fit(
    forms: _Forms, u: np.ndarray, tau: float | None
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None:
    """Weights lam >= 0 summing to one and mu >= 0 fitted by nonnegative least squares to the
    optimality conditions 2Au - nu / u = 0 at u, together with the series the bound covers: all of
    them (basis I), or at tau = 0 the solutions of the R^2 = 0 equations (an orthonormal basis of
    them) with u moved onto them. mu is empty at tau = 0 and without an R^2 condition (tau None).
    None if no admissible weights or no positive point result."""
    months = len(u)
    N = [forms.variance[c] for c in col.CURRENCIES]
    M = [forms.explained[c] for c in col.CURRENCIES]
    if tau is None:
        basis = np.eye(months)
        conditions = []
    elif tau < 1e-12:
        basis = null_space(np.vstack([forms.hedges[c].T * forms.growth[c] for c in col.CURRENCIES]))
        u = basis @ (basis.T @ u)
        conditions = []
    else:
        basis = np.eye(months)
        conditions = [2 * (m - tau * n) @ u for m, n in zip(M, N, strict=True)]
    if np.any(u <= 0):
        return None
    # The last equation, sum(lam) = 1, keeps the fit away from the zero solution.
    system = basis.T @ np.column_stack([2 * n @ u for n in N] + conditions + [-1 / u])
    system = np.vstack([system, np.r_[np.ones(len(N)), np.zeros(len(conditions) + 1)]])
    weights = nnls(system, np.r_[np.zeros(basis.shape[1]), 1.0], maxiter=10 * system.shape[1])[0]
    if weights[: len(N)].sum() <= 0:
        return None
    weights = weights / weights[: len(N)].sum()
    return basis, u, weights[: len(N)], weights[len(N): len(N) + len(conditions)]


def _bound(
    forms: _Forms, basis: np.ndarray, u: np.ndarray, lam: np.ndarray, mu: np.ndarray, tau: float | None
) -> float:
    """Lower bound on the largest annualised volatility of any v > 0 in the span of ``basis`` with
    sum(ln v) >= 0 whose largest R^2 is at most tau: an analytical inequality, evaluated in floating
    point with the smallest eigenvalue taken conservatively. Every such v has
    max_c v'N_c v >= v'Av with A = sum lam_c N_c + sum mu_c (M_c - tau N_c), and for nu >= 0,
    v'Av >= phi(v) = v'Av - nu sum(ln v). If the smallest eigenvalue l of A on the span is
    positive, phi(v) >= phi(u) - |grad phi(u)|^2 / (4 l) for the anchor u (step 2)."""
    N = [forms.variance[c] for c in col.CURRENCIES]
    M = [forms.explained[c] for c in col.CURRENCIES]
    # mu is empty without an R^2 condition, so the second sum may add nothing.
    zero = np.zeros_like(N[0])
    A = sum((weight * n for weight, n in zip(lam, N, strict=True)), zero) + sum(
        (m_ * (m - tau * n) for m_, m, n in zip(mu, M, N, strict=False)), zero
    )
    A = (A + A.T) / 2
    eigenvalues = np.linalg.eigvalsh(basis.T @ A @ basis)
    # A computed eigenvalue may exceed the exact one by about n * eps * |A| (the usual estimate, not
    # a verified bound); subtracting that keeps the curvature, and so the bound, from being overstated.
    smallest = eigenvalues[0] - len(eigenvalues) * np.finfo(float).eps * np.abs(eigenvalues).max()
    if smallest <= 0:
        return 0.0  # phi has no lower bound from this argument; only the trivial bound remains
    along = basis.T @ (2 * A @ u)
    against = basis.T @ (1 / u)
    nu = max(0.0, float(along @ against / (against @ against)))  # the nu >= 0 with the smallest gradient
    gradient = along - nu * against
    bound = u @ A @ u - nu * np.log(u).sum() - gradient @ gradient / (4 * smallest)
    return math.sqrt(max(bound, 0.0) * 12 / (len(u) - 1))  # a negative value gives only the trivial bound


def _quadratic(form: np.ndarray, y: np.ndarray) -> float:
    """u' form u at the growth factors u = e^y."""
    u = np.exp(y)
    return float(u @ form @ u)


def _quadratic_gradient(form: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Gradient of ``_quadratic`` with respect to y."""
    u = np.exp(y)
    return 2 * (form @ u) * u


def _volatility(forms: _Forms, currency: str, y: np.ndarray) -> float:
    """Annualised volatility of the series counted in ``currency`` (step 1)."""
    return math.sqrt(_quadratic(forms.variance[currency], y) / (len(y) - 1) * 12)
