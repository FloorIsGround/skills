# No-Code Numerical Reproduction Pattern

When a theory paper has **no official implementation** and its claims are **asymptotic rates, identities, inequalities, or protocol comparisons**, build a self-contained CPU-only Python script that directly tests each claim with synthetic data. Every formula in the paper becomes a line of code. Every theorem becomes an OLS regression on the predicted scale.

## When to Use This Pattern

- Paper provides closed-form formulas, bounds, rates, or identities — not black-box training
- No official repo, or repo is empty/broken
- Claims are about **what** the loss scales like, not just **that** the method works
- You need evidence of claims' internal consistency *before* attempting a full empirical reproduction

## Template Structure

A reproduction script decomposes into dataclass-typed result containers, standalone experiment functions, and a suite runner. The typical 5-experiment layout:

```
1. Identity check    — "E[x * residual] = 0" (gradient stationarity)
2. Decomposition     — "L(q) - L(p*) = D(p*||q)" (KL loss decomposition)
3. Scaling upper     — "excess = O(M/√D)"  (regression on predicted rate)
4. Scaling lower     — "excess = Ω(k/D)"   (regression on predicted rate)
5. Protocol compare  — "logits > probabilities" (structured comparison)
```

## Data Generation Strategy

### BAD: Independent Gaussian Features (masked aggregation)

```python
# DO NOT use this for depth-scaling experiments:
X = np.random.normal(0, 1, (n, d))
y = bernoulli(sigma(X @ theta))
```

With independent features, a single agent seeing M features can already make a good prediction. The need for depth disappears — every agent has a direct signal about the label. This makes excess loss ≈ 0 at depth 2, masking the O(1/√D) scaling.

### GOOD: Hard-Instance Features (exposes the bottleneck)

```python
# Use the paper's Section 4.1 construction:
Z = np.random.normal(0, 1, (n, d))      # independent latents
X[:, 0] = Z[:, 0]                         # x_1 = Z_1
X[:, i] = Z[:, i] - Z[:, i-1]            # x_i = Z_i - Z_{i-1}  (i>1)
y ~ Bernoulli(sigma(Z_d))                 # label depends on last latent only
```

Individual features are **differences** of i.i.d. latents — each alone is nearly uninformative about the target Z_d. The global optimum requires reconstructing the prefix sum `Z_1 + (Z_2-Z_1) + ... + (Z_d - Z_{d-1}) = Z_d`, which needs all features. This forces aggregation to actually show progress as depth increases.

Assignment for M-coverage experiments:
```python
def features_for_agent(i):
    return [(i + j) % d for j in range(M)]  # cyclic M-coverage
```

## Pre-Registering Asymptotic Invariants

Before fitting, record:

| Claim | Predicted relation | Regression form | Expected diagnostics |
|---|---|---|---|
| Lemma 3.1 | E[x(p*-y)] ≈ 0 | raw mean | all ≤ 1e-4, Bonferroni p >> α |
| Lemma 3.3 | L(q)-L(p*) = D(p*‖q) | absolute error | gap < 1e-4 at n=50000 |
| Lemma 3.4 | D ≥ 2·E[(p*-q)²] | gap = D - 2MSE | gap ≥ 0 |
| Theorem 3.8 | excess ≤ C·M/√D | excess ~ β₀ + β₁·(1/√D) | β₁ > 0, R² > 0.8 |
| Theorem 4.5 | excess ≥ C·k/D | excess ~ β₀ + β₁·(k/D) | β₁ > 0, R² > 0.9 |

## Regression Diagnostics on Theory Scales

Fit OLS on the **theory-predicted independent variable**, not raw D:

```python
sqrt_D_inv = [1.0 / math.sqrt(D) for D in D_values]
excess_losses = [...]  # collected

# OLS: excess ~ β₀ + β₁·(1/√D)
A = np.column_stack([np.ones_like(sqrt_D_inv), sqrt_D_inv])
beta = np.linalg.lstsq(A, excess_losses, rcond=None)[0]

# R²
residuals = excess_losses - A @ beta
ss_res = np.sum(residuals**2)
ss_tot = np.sum((excess_losses - np.mean(excess_losses))**2)
R2 = 1 - ss_res / (ss_tot + 1e-15)
```

**Interpretation:**
- R² > 0.8: the predicted scaling rate cleanly explains the excess loss variation
- β₁ > 0: direction consistent with theory (positive slope on 1/√D or k/D)
- β₀ ≈ 0: intercept near zero means no constant offset — the bound is tight
- If R² < 0.6 but slope is positive: the rate is right but additional D⁻¹ or saturation terms appear at finite depth

## Pitfalls

1. **Independent Gaussians mask aggregation.** If each agent can directly predict from its local features alone, there's nothing to aggregate. Use hard-instance features (differences of latents) to make individual views genuinely uninformative.

2. **Numerical floor at large D.** Logistic regression on augmented features (local + parent logit) can achieve excess loss < 1e-8 beyond depth D ≈ 20. The O(1/√D) rate is asymptotic; early D (2–16) shows it, later D saturates at floating-point precision. Report the fitting window explicitly.

3. **LogisticRegression convergence on augmented features.** When features include a near-optimal parent logit, the problem is almost perfectly separable. Set `C=1e10` (low regularization), `max_iter=2000`, `tol=1e-8`. Use `clamp` on probabilities before `log_loss` to avoid log(0).

4. **Pass-through baseline should be nontrivial.** Don't use zeros — use random projection of local features so the baseline represents "untrained sequential aggregation," not silence.

5. **Multi-rep averaging for depth experiments.** Single-pass excess loss at a given D is noisy. Average over 3–5 random seeds per depth point before fitting the regression.

6. **Bonferroni correction on orthogonality p-values.** With d features and n samples, each feature's residual correlation gets a t-test. With d=10 and α=0.01, the per-test threshold is α/d = 0.001. A single feature with p < 0.001 doesn't disprove orthogonality — check if it's the same feature across multiple seeds.

## Worked Example

The full 5-experiment suite with all formulas, data generation, estimators, seeds, raw metrics, regression fits, and evidence limits is at:

`repro_icml30204_design.py` from the ICML 2026 paper #30204 session.

Key numbers from that session (quick mode, n=10000):

| Check | Value | Verdict |
|---|---|---|
| Max |residual corr| 6.6e-5 | ✅ ≈ 0 |
| Decomposition error | 5.0e-6 | ✅ identity holds |
| Pinsker gap | 0.004 | ✅ D ≥ 2·MSE |
| Depth scaling R² | 0.68 | ⚠️ moderate (early D captures slope) |
| Lower bound R² | 0.94 | ✅ strong linear fit |
| Lower bound slope | 0.04 | ✅ positive (Ω(k/D)) |
| Logit vs prob excess | 3.6e-9 vs 0.04 | ✅ logits decisively better |

Full mode (n=50000) improves all diagnostics: depth R² → 0.82, lower bound R² → 0.98.
