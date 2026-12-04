Here's the same note with the reasoning added, so the agent can check each decision. Everything between the lines is meant to be pasted.

---

## Hedge construction: decisions and reasoning

### 1. Monthly-rolled 1-month forwards, portfolio rebalanced monthly

**Decision:** at each month-end, size a 1-month forward (short x / long c) to the holding's value and hold it to expiry. The portfolio return is the mean of the monthly simple returns.

**Why:**
- This is the industry-standard construction. MSCI's hedged indices roll 1-month forwards at each month-end, priced with WM/Reuters 1-month forward rates.
- It matches the data frequency: the MSCI stock data is monthly.
- **Do not use the old notebook's `prod(levels) ** (1/6)`.** The geometric mean of the levels is not a rebalanced portfolio. For a continuously rebalanced portfolio, d ln V = Σ wᵢ d ln Sᵢ + ½(Σ wᵢσᵢ² − σ_p²) dt. The geometric mean keeps only the first term and drops the excess growth term, which is never negative.
  - Measured gap between rebalanced and geometric mean: 0.33%/yr (USD base, 8.32% vs 7.99% CAGR).
  - The formula predicts 0.31%/yr from the sample variances.
  - So monthly rebalancing is already close to continuous rebalancing; how often you rebalance is not the issue.

### 2. Forward P&L formula (linear)

**Decision:** `f = cash_c_growth / cash_x_growth − (c-per-x growth)`; hedged return = `R + f`.

**Why:**
- Short Q = V/S₀ units of x at the covered-interest-parity forward price F₀ = S₀ · (cash_c growth / cash_x growth). The P&L is Q · (F₀ − S₁) = V · (F₀/S₀ − S₁/S₀), which is linear in the spot move.
- The first `prep.py` used `(cash_c/cash_x) / (c-per-x growth) − 1`. That expands to −Δ + Δ² + …, so it overstated hedged returns by roughly the currency's variance, about 0.8%/yr.
  - The corrected linear form agrees with an independently simulated tradable scheme (see 4).
  - Correcting it hardly moved the regression positions (≤ 0.03), only the average return levels.

### 3. No product-form (quanto) hedge

**Decision:** do not use the old notebook's `local value × cash_c / cash_x`.

**Why:**
- That form is a quanto: local return plus carry. A real rolled forward hedge earns that plus cov(local return, FX return).
- Measured CAGR gap between the product form and the forward hedge:

| Investor currency | Gap |
|---|---|
| USD | about 0.02 pp/yr |
| CHF | about 0.1 pp/yr |
| JPY | about 0.3 pp/yr |
| EUR | about 0.3 pp/yr |
| GBP | about 0.4 pp/yr |
| CAD | about 0.6 pp/yr |

- So it is not a cosmetic simplification.

### 4. OECD 3-month interbank rates used as the 1-month rate

**Decision:** price the 1-month forwards with `IR3TIB01…M156N`.

**Why there's no better source:**
- FRED has no complete 1-month series for these six currencies over 2002–2025. The LIBOR tenors were discontinued in 2021–2023 and removed from FRED, and CAD never had LIBOR.
- The OECD overnight series (`IRSTCI01…M156N`) stop in March 2024 for CH and September 2024 for EZ.

**Why the error is small:**
- Only the rate *difference* between the two currencies enters a forward. The error is the difference between the two currencies' 1M-to-3M term spreads.
- That's typically a few basis points a year, larger only in short episodes (rate-cycle turns, 2008 credit premia). Its sign flips with the rate cycles, so the average bias per pair is likely below 10 bp/yr.

**Validation:**
- `layered_check.py` simulates a strategy that is tradable with 3-month contracts only:
  - three overlapping 3-month forwards, each priced at entry with the 3-month rate;
  - each settled at expiry against the actual spot rate, with the P&L reinvested when it settles;
  - phased in over the first 3 months.
- Its hedged-portfolio CAGR is within 0.12 pp/yr of the monthly model for all six investor currencies.

**Why the conclusions are safe:**
- The forwards' monthly swings are almost entirely FX moves (about 2–3% a month). The carry error is about 0.01% a month and changes slowly.
- So volatility, regression positions and best-hedge rankings, which carry the conclusions, are effectively unaffected. Only CAGR and Sharpe levels move, by basis points.

### 5. Alternatives considered and rejected

- **Layered 3-month contracts as the main model:** needs contract bookkeeping, and it can't produce monthly returns without 1M and 2M rates to value the open contracts. It is useful only as the one-off validation in 4.
- **Three interleaved quarterly sets with 3-month forwards held to expiry:** exact on rates, but only about 94 observations per set, and pooling them needs overlapping-return HAC. It would add complexity to fix an error of a few basis points.
- **MSCI hedged indices as the hedge data:** they use real forward rates and include the basis, but the full investor-currency × index grid doesn't exist, the cross pairs are missing, and MSCI USA hedged to GBP only starts in 2008.
  - Chaining forwards through USD would cover the grid, but it takes about 20 manual downloads and still leaves the GBP gap.
- **Overnight rates compounded over the month:** in principle the cleanest match (a daily-rolled tom-next hedge, aligned to the holding month). Coverage ends in 2024, and overnight-rate definitions differ by country.

### 6. Caveats to state in the notebook

- The 1-month rate is taken as equal to the 3-month rate (see 4).
- The cross-currency basis is ignored. Return levels can be off by up to tens of bp/yr for some pairs after 2008.
- OECD rates are monthly averages dated the 1st, so they are slightly out of line in time with the month-end stock returns.
- All three affect only the average hedge return (CAGR, Sharpe), not volatility, regressions or rankings.

**Reference files:**
- `prep.py`: the corrected forward formula.
- `results.txt`, `results_bonds.txt`: baselines produced with the corrected formula.
- `layered_check.py`: the validation in 4.

---

`layered_check.py` isn't in the repo yet, so here it is to add alongside the other reference files:

The note above is ready to paste for the agent. It sets out each decision with the reasoning and the measured numbers behind it, so the agent can check them.

The one file it refers to that isn't in your repo yet is `layered_check.py`, which I've just sent. Put it next to `prep.py`, `results.txt` and `results_bonds.txt`, which the agent should already have.
