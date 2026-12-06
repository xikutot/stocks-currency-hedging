### The problem

Can a series be built that no investor's currency hedge explains, and how volatile must it be?

**The series.** Let $y \in \mathbb{R}^T$ hold the series' monthly log returns, counted in USD, over the $T$ months of the sample, and $u = e^{y}$ (elementwise) its monthly growth factors. Log returns keep the series' value strictly positive, which excludes the degenerate answer of a series with zero value and no currency exposure left. The series must end at its starting value in USD:

$$
\sum_t y_t = 0, \qquad \text{that is} \qquad \prod_t u_t = 1.
$$

This fixes the cumulative USD growth at one and removes the otherwise free common scale of the growth factors. Adding the same constant $b$ to every $y_t$ would leave every $R^2_c$ below unchanged but multiply every volatility $\sigma_c$ by $e^b$; without the condition, a uniformly shrinking series could reach arbitrarily low volatility by approaching zero value.

**Counted in each currency.** Let $g_{c,t} = X_{c,t} / X_{c,t-1}$ be the monthly growth of investor currency $c$'s units per USD, with $X_{c,t}$ the units of $c$ per USD at month-end $t$. Counted in $c$, the series returns $r_{c,t} = g_{c,t} \cdot u_t - 1$ in month $t$. These returns are hedged like an index's, by the same regression as its risk-minimising currency hedge, and measured by

$$
\begin{array}{ll}
R^2_c: & \text{the } R^2 \text{ of the least-squares regression of } r_c \text{ on a constant and investor } c\text{'s forward returns, one per other investor currency,} \\
\sigma_c: & \sqrt{12} \cdot \operatorname{sd}(r_c), \text{ with sd the sample standard deviation (denominator } T - 1\text{).}
\end{array}
$$

Annualised volatility is built here from monthly returns, as their standard deviation times $\sqrt{12}$; it is not built from daily returns, as is common, and it is not the volatility of compounded twelve-month returns.

**The problems.** At a volatility cap $\bar\sigma$, the series least explained by currencies is

$$
\begin{array}{ll}
\text{capped:} & \min_y \max_c R^2_c \quad \text{subject to} \quad \max_c \sigma_c \le \bar\sigma.
\end{array}
$$

Solved for every cap, it traces a frontier of the lowest largest $R^2$ against the cap. Its two ends are the least volatile series whatever its $R^2$, and the least volatile series that no investor's forwards explain at all:

$$
\begin{array}{ll}
\text{least volatile:} & \min_y \max_c \sigma_c \\
\text{unexplained:} & \min_y \max_c \sigma_c
\quad \text{subject to} \quad R_c^2 = 0 \quad \text{for every } c
\end{array}
$$

$R^2_c = 0$ means that the investor's forwards explain nothing of the series in this linear, in-sample regression; it does not exclude other hedges, nonlinear relations or out-of-sample strategies. The cap limits the volatility as defined above, not drawdowns or tail losses.

### What the solutions guarantee, and why

**Goal.** The constructed series should not be far from the best possible: no other series may do much better at what its problem asks. For each series, "better" means:

- capped: a lower largest $R^2$ within the cap;
- least volatile: a lower largest volatility; as the left end of the frontier, it must also have the lowest $R^2$ at its volatility;
- unexplained: a lower largest volatility among the series with $R^2 = 0$.

That the series meet their conditions is checked directly: the cap, the zero sum, and every $R^2_c$ and $\sigma_c$ in the results. That none does much better cannot be read from the solvers: a convex solver (e.g. cvxpy with Clarabel) for the ends and a local optimiser (e.g. scipy's SLSQP) for the capped series each return a series, not a measure of how much better another could be. The argument below computes that measure: a lower bound that no series satisfying the corresponding constraints can undercut, from the data and admissible weights, with the found series as anchor.

1. Volatility and $R^2$ are written as quadratic forms in the growth factors $u$.
2. They give a lower bound on the volatility of every series explained no more than a given level, which settles the two ends.
3. The same bound, turned around, settles the capped series.

**Step 1: volatility and $R^2$ as quadratic forms.** Stacked over the months, the returns counted in $c$ are $r_c = G_c\, u - \mathbf{1}$ with $G_c = \operatorname{diag}(g_{c,1}, \ldots, g_{c,T})$. Let $D = I - \frac{1}{T} \mathbf{1} \mathbf{1}^\top$ demean a series, $F_c$ hold investor $c$'s forward returns, demeaned, and $P_c$ be the projection onto its columns. Demeaning removes the constant, so the demeaned returns are $D\, G_c\, u$, and the regression's fitted part is $P_c\, G_c\, u$. With the positive semidefinite matrices

$$
N_c = G_c\, D\, G_c, \qquad M_c = G_c\, P_c\, G_c,
$$

the variance of $r_c$ is $u^\top N_c\, u / (T-1)$, so $\sigma_c^2 = \frac{12}{T-1}\, u^\top N_c\, u$, and the forwards explain $u^\top M_c\, u / (T-1)$ of it. Hence a series is explained at most $\tau$ in currency $c$, $R^2_c \le \tau$, exactly when

$$
u^\top (M_c - \tau N_c)\, u \le 0,
$$

taking $R^2_c = 0$ where the return in $c$ does not vary. For $\tau = 0$ this means $u^\top M_c\, u = 0$, which, $M_c$ being positive semidefinite, is the linear equations $F_c^\top G_c\, u = 0$, one per forward.

**Step 2: a lower bound on volatility, and the two ends.** Fix an $R^2$ level $\tau$, and take any series $u$ with $\sum_t \ln u_t \ge 0$ (every series of the problems qualifies, since theirs sum to zero) that is explained at most $\tau$ in every currency. For weights $\lambda_c \ge 0$ summing to one, $\mu_c \ge 0$ and $\nu \ge 0$,

$$
\begin{array}{lll}
\max_c u^\top N_c\, u & \ge \sum_c \lambda_c\, u^\top N_c\, u & \text{a weighted average is at most the largest value,} \\
& \ge u^\top A\, u, \quad A = \sum_c \lambda_c N_c + \sum_c \mu_c (M_c - \tau N_c) & \text{every added term is at most zero (step 1),} \\
& \ge \varphi(u) = u^\top A\, u - \nu \sum_t \ln u_t & \text{since } \sum_t \ln u_t \ge 0.
\end{array}
$$

The last expression, $\varphi$, no longer involves the conditions, and it can be bounded from below from a single point. If the smallest eigenvalue $\ell$ of $A$ is positive, $\varphi$ is strongly convex with parameter $2\ell$ (the logarithm only adds curvature), so for any positive $\hat u$ (Boyd and Vandenberghe, *Convex Optimization*, section 9.1.2)

$$
\varphi(u) \;\ge\; \varphi(\hat u) - \frac{\lVert \nabla \varphi(\hat u) \rVert^2}{4 \ell}, \qquad \nabla \varphi(\hat u) = 2 A\, \hat u - \nu / \hat u.
$$

Taking $\hat u$ as the found series therefore gives a number below which no series explained at most $\tau$ can go: times $\frac{12}{T-1}$, it bounds $\max_c \sigma_c^2$ from below. Its square root, or $0$ if it is negative, is the reported volatility lower bound. The inequalities hold for any such weights; the weights only decide how close the bound comes to the found series. They are fitted to make it close, then adjusted to meet their conditions exactly; if that fails, or $\ell$ is not positive, only the trivial bound $0$ is reported.

The two ends use this bound at their own condition. The least volatile series has no $R^2$ condition, so its bound is taken with $\mu = 0$; the condition then plays no part, and the bound covers every series. The unexplained series has $\tau = 0$, where the condition is the linear equations of step 1, so its bound is taken over their solutions: with $Q$ an orthonormal basis of them, every such series is $u = Q z$, and the same argument with $\mu = 0$ applies in $z$, using the smallest eigenvalue of $Q^\top A Q$, the gradient $Q^\top (2A\hat u - \nu / \hat u)$, and the found series projected onto the solutions as $\hat u$, which must stay positive; otherwise only the trivial bound $0$ is reported.

The least volatile series is also the left end of the frontier, which asks, among the series with the lowest volatility, for the one with the lowest $R^2$. There is only one such series. The lowest largest volatility $s$ is positive: $s = 0$ would need $g_{c,t}\, u_t$ constant over time in every currency, and so every ratio $g_{c,t} / g_{d,t}$ of two investor currencies' growth constant, which the data rule out. If two different series $u_1 \ne u_2$ both reached $s$, their average $\bar u$ would have a largest volatility of at most $s$, each $\sigma_c$ being the length of a linear function of $u$, and, $\ln$ being strictly concave, $\sum_t \ln \bar u_t > 0$. Scaling $\bar u$ down to a zero sum would keep every $R^2_c$ and multiply every $\sigma_c$ by a factor below one, giving a largest volatility below $s$, which is impossible. So the least volatile series' $R^2$ is the only one, and hence the lowest, at its volatility. This concerns the exact optimum; the found series reaches its volatility up to the gap to its bound.

**Step 3: the capped series.** For the capped series, the bound is turned around. Its largest $R^2$ is $\tau$; the bound is evaluated at a slightly lower level $\tau' < \tau$, keeping the weights and $\hat u$ but recomputing $A$, $\ell$, $\nu$ and the gradient for $\tau'$. If it then exceeds the cap, by a small relative margin as a numerical safety buffer against rounding, no series within the cap is explained at most $\tau'$. Since the capped series is within the cap and reaches $\tau$, the lowest largest $R^2$ possible within the cap, $\tau^*$, satisfies

$$
\tau' < \tau^* \le \tau.
$$

Any such $\tau'$ is valid; it is searched downwards from $\tau$, and the first found is kept as the reported $R^2$ lower bound; if none is found, none is reported.

**What this establishes.** The gap between each bound and its series is how much better any series could be: for the two ends, a lower largest volatility at most down to the bound; for the capped series, a lower largest $R^2$ at most down to $\tau'$. The inequalities are exact; they are evaluated in floating point, with the smallest eigenvalue reduced by the usual estimate of its rounding error, so that it does not overstate $\ell$, and $Q$ is computed to rounding accuracy.
