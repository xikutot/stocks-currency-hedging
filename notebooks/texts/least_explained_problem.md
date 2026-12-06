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
