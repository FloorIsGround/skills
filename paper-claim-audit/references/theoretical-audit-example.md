# Theoretical Audit Example: Joint Model and Data Sparsification via the Marginal Likelihood

**Paper:** arXiv 2605.29908, ICML 2026 (OpenReview vMcu1h3fOV)  
**Session date:** 2026-07-15  
**Source text:** `~/Desktop/reproductions/joint-ard-vMcu1h3fOV/paper.txt` (2265 lines)  
**What this example shows:** A full theoretical/mathematical claim audit — terminology checks, equation anchoring, independent re-derivation of EM/MacKay/ℓ2-IRLS/ℓ1-IRLS updates, and cross-method algebraic consistency.

---

## Terminology Audit Key Findings

| Check | Paper's choice | Correct? | Notes |
|---|---|---|---|
| λ_i (noise) | **Variance** (N(0, λ_i), InvGamma prior) | ✓ | Consistent throughout |
| γ_j (weights) | **Precision** (N(0, γ_j⁻¹), Gamma prior) | ✓ | Consistent throughout |
| Conjugacy claim | Gaussian-on-Gaussian for θ; Gamma/InvGamma for hyperparameters | ✓ | Not full joint — this is standard SBL |
| "Symmetry" γ vs λ | Precision (γ) vs Variance (λ) — structurally symmetric but inversely parameterized | ⚠️ | Relevance scores use 1/γ and 1/λ (one is inverse precision, other inverse variance) |

---

## Cross-Method Algebraic Consistency (Key Integrity Check)

All four λ_i updates **should be independently checked** to see if they truly agree:

| Comparison | Expected relation | Verdict |
|---|---|---|
| EM λ_i ↔ MacKay λ_i | **Identical** (same stationarity condition `∂L/∂λ_i = 0`) | ✓ |
| EM λ_i ↔ ℓ2-IRLS λ_i | **Algebraically equivalent** via Woodbury identity on Π_y | ✓ — `λ_i²·[Π_y]_{ii} = λ_i - x_i^T Σ_θ x_i` |
| EM λ_i ↔ ℓ1-IRLS λ_i | **Different** (ℓ1 uses `√(z_i)` form, not additive) | ✓ — paper acknowledges this in Tab 5 |
| EM γ_j ↔ MacKay γ_j | Equivalent at fixed point via `γ_j × EM = rearrangement` | ✓ |
| EM γ_j ↔ ℓ2-IRLS γ_j | Equivalent at convergence (when θ_j = μ_{θ,j}) | ✓ |

---

## Re-derivation Templates (copy-and-adapt for other papers)

### EM λ_i update
1. Complete-data: `log p(y,θ|γ,λ) = Σ_i [ -½log(2π) - ½log λ_i - (y_i - x_i^T θ)²/(2λ_i) ] + Σ_j [ ½log γ_j - γ_j θ_j²/2 ]`
2. E-step: `q_t(θ) = N(μ_θ, Σ_θ)` where `Σ_θ = (Γ + X^T Λ⁻¹ X)⁻¹`, `μ_θ = Σ_θ X^T Λ⁻¹ y`
3. M-step for λ: `Q(·,λ) = Σ_i [ -½log λ_i - (1/(2λ_i))·E[(y_i - x_i^T θ)²] ]`
4. Derivative: `∂Q/∂λ_i = -1/(2λ_i) + 1/(2λ_i²)·E[(y_i - x_i^T θ)²] = 0`
5. Solve: `λ_i = E[(y_i - x_i^T θ)²] = (y_i - x_i^T μ_θ)² + x_i^T Σ_θ x_i` (law of total variance)

### MacKay λ_i update (via first-order optimality)
1. Objective: `L(γ,λ) = log|Σ_y| + y^T Σ_y⁻¹ y` where `Σ_y = Λ + XΓ⁻¹X^T`
2. Derivative: `∂L/∂λ_i = [Π_y]_{ii} - ([Π_y y]_i)²` where `Π_y = Σ_y⁻¹`
3. Woodbury: `Π_y = Λ⁻¹ - Λ⁻¹ X Σ_θ X^T Λ⁻¹`
4. Component: `[Π_y]_{ii} = 1/λ_i - (1/λ_i²)·x_i^T Σ_θ x_i`, `[Π_y y]_i = r_i/λ_i`
5. Plug in → `1/λ_i - q_i/λ_i² - r_i²/λ_i² = 0` → multiply by λ_i² → `λ_i - q_i - r_i² = 0`
6. Result: `λ_i = r_i² + q_i` (identical to EM)

### ℓ1-IRLS λ_i update (structural difference)
1. Surrogate: `L_IRLS = Σ_i (r_i²/λ_i + z_i·λ_i)` where `z_i = [Π_y]_{ii}`
2. Minimize: `∂/∂λ_i: -r_i²/λ_i² + z_i = 0` → `λ_i² = r_i²/z_i` → `λ_i = |r_i|/√z_i`
3. Note: This is **not the same** as EM's additive form — the ℓ1 surrogate induces a different λ_i structure

---

## Common Pitfalls When Auditing Theoretical Claims

- **Papers may claim "closed-form updates" for ℓ1-IRLS** when only the γ and λ sub-updates are closed-form; the θ subproblem typically requires ADMM or another convex solver. Check the paper's own statements for consistency.
- **"Preserves conjugacy"** can mean component-wise conjugacy (standard in SBL) or full-joint conjugacy (which it does not have). Check which level the paper means — the abstract can be ambiguous even when §2 is precise.
- **Inverse parameterization symmetry**: When a paper treats two parameter classes "symmetrically" but one is a precision and the other a variance, the relevance scores (inverses) invert the interpretation. This is mathematically sound but can confuse readers.
- **Back-computing baseline RMSE** from claimed percentage improvements over a hidden homoscedastic baseline is a powerful cross-check. If implied baselines cluster poorly (>10% spread), different methods likely used different baselines.
