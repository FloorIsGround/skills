# Empirical Memo: Claim 3 & 4 Audit — Joint Model and Data Sparsification via the Marginal Likelihood

**Paper:** arXiv 2605.29908, ICML 2026, OpenReview vMcu1h3fOV  
**Repo:** https://github.com/alextimans/robust-sbl  
**Audit date:** 2026-07-15  
**Workspace:** ~/reproductions/joint-ard-vMcu1h3fOV/

---

## 1. Table 3 — Primitive Values (10% contamination, avg. over 10 trials, ±1σ)

### Energy
| Method | RMSE | ESS(θ)% | ESS(y)% | Claimed Δ% |
|---|---|---|---|---|
| OLS | 5.73±0.71 | 100 | 100 | — |
| Ridge | 2.79±0.31 | 96.0 | 100 | — |
| GP | 2.85±0.29 | 9.2 | 100 | — |
| Student-t | 2.23±0.17 | 100 | 92.5 | — |
| Huber | 2.14±0.23 | 100 | 83.5 | — |
| **EM** | **1.89±0.14** | 29.4 | 91.2 | −32.07% |
| MacKay | 1.97±0.16 | 6.7 | 88.4 | −29.70% |
| ℓ₂-IRLS | 1.89±0.15 | 39.5 | 91.0 | −31.89% |
| ℓ₁-IRLS | 2.48±0.54 | 18.5 | 95.4 | −25.46% |
| Grad. (Primal) | 2.28±0.27 | 11.8 | 64.4 | −18.52% |
| Grad. (Dual) | 2.28±0.27 | 11.1 | 64.4 | −18.42% |

### Carbon
| Method | RMSE | ESS(θ)% | ESS(y)% | Claimed Δ% |
|---|---|---|---|---|
| OLS | 0.118±0.006 | 100 | 100 | — |
| Ridge | 0.053±0.004 | 92.6 | 100 | — |
| GP | 0.053±0.005 | 16.9 | 100 | — |
| Student-t | 0.028±0.003 | 100 | 90.2 | — |
| Huber | 0.015±0.004 | 100 | 90.1 | — |
| **EM** | **0.015±0.004** | 15.3 | 92.0 | −69.91% |
| MacKay | 0.016±0.004 | 2.7 | 90.8 | −67.93% |
| ℓ₂-IRLS | 0.014±0.004 | 22.7 | 91.5 | −70.34% |
| ℓ₁-IRLS | 0.020±0.003 | 1.9 | 93.1 | −71.53% |
| Grad. (Primal) | **0.013±0.004** | 4.2 | 89.6 | −72.62% |
| Grad. (Dual) | **0.013±0.004** | 3.7 | 89.6 | −72.63% |

### Protein
| Method | RMSE | ESS(θ)% | ESS(y)% | Claimed Δ% |
|---|---|---|---|---|
| OLS | 2932.8±412.3 | 100 | 100 | — |
| Ridge | 957.2±96.0 | 90.9 | 100 | — |
| GP | 880.5±70.2 | 27.7 | 100 | — |
| Student-t | 1060.3±134.8 | 100 | 89.7 | — |
| Huber | 653.8±140.6 | 100 | 88.5 | — |
| **EM** | **525.8±116.3** | 11.7 | 91.7 | −44.95% |
| MacKay | 520.6±129.6 | 5.2 | 90.2 | −45.12% |
| ℓ₂-IRLS | 524.0±115.4 | 19.0 | 91.5 | −44.91% |
| ℓ₁-IRLS | 601.6±103.5 | 7.3 | 92.5 | −60.88% |
| Grad. (Primal) | 565.1±129.8 | 9.8 | 87.1 | −40.81% |
| Grad. (Dual) | 565.5±130.1 | 8.2 | 87.0 | −40.75% |

---

## 2. Recomputation of Claimed Relative RMSE Reductions

**Formula:** `claimed_Δ% = 100 × (hetero_RMSE − homo_RMSE) / homo_RMSE`  
**Back-compute:** `implied_homo_RMSE = hetero_RMSE / (1 + claimed_Δ/100)`

### Self-consistency results

| Dataset | Method Cluster | Implied homo RMSE | ℓ₁-IRLS | Anomaly |
|---|---|---|---|---|
| Energy | EM, MacKay, ℓ₂-IRLS, Grad | ~2.78–2.80 | 3.327 (+19.6%) | ⚠️ |
| Carbon | EM, MacKay, ℓ₂-IRLS, Grad | ~0.047–0.050 | 0.070 (+40.9%) | ⚠️ |
| Protein | EM, MacKay, ℓ₂-IRLS, Grad | ~949–955 | 1538 (+61.0%) | ⚠️⚠️ |

**Verdict:** EM, MacKay, ℓ₂-IRLS, Gradient methods share the same implied homoscedastic baseline — highly consistent (<1% spread on Energy, <6% on Carbon/Protein). ℓ₁-IRLS uses a **different homoscedastic procedure**, inflating its claimed reductions. Account for this when comparing methods.

---

## 3. Support/Sparsity Ranges

### ESS(y) at 10% contamination
- **Most heteroscedastic methods:** 88–92% — consistent with 10% contamination rate
- **Gradient on Energy:** 64.4% — anomalous (paper notes "learning sensitivity")
- **Robust baselines (Student-t, Huber):** 83.5–92.5% — comparable

### ESS(θ) range across methods
- **Minimum:** 1.9% (ℓ₁-IRLS, Carbon)
- **Maximum:** 39.5% (ℓ₂-IRLS, Energy)
- **MacKay consistently most aggressive** (2.7–6.7%)
- **ℓ₂-IRLS consistently densest** (19.0–39.5%)

---

## 4. Experimental Protocol Details

### Tabular Regression (§5.2)
| Parameter | Value |
|---|---|
| Datasets | 9 UCI/OpenML sets (n=308–45730, d=4–18) |
| Target selection | First target only for multi-target datasets |
| Feature mapping | Random Fourier Features → RBF kernel, d=256 |
| Split | 20% hold-out test (uncontaminated), train capped at 2000 |
| Preprocessing | Targets standardized to zero mean, unit variance; features standardized |
| Contamination | 10% of training; ỹᵢ = yᵢ + a·sᵢ·δᵢ; a=3.0, sᵢ∈{−1,+1}, δᵢ∼N(1, 0.25²) |
| Trials | 10, ±1σ |
| Seeds | **NOT SPECIFIED** |
| γ₀ / λ₀ | 0.1 (fixed scalar) |
| Damping η | [5×10⁻⁴, 2×10⁻²] — **exact values per method NOT specified** |
| Clipping | ϵ_min∈[10⁻⁶,10⁻³], ϵ_max∈[10²,10⁶] |
| Convergence | rel ℓ∞ change < 10⁻⁶, patience=5 |
| Warm-start | γ-only for 50–300 steps, λ every 2–5 iterations |
| Framework | PyTorch (SBL), scikit-learn (Ridge, Huber, RFF), GPyTorch (GP), ADAM (gradient) |

### Kernel/RVM (§5.3, Fig 4, Tables 6–7)
| Parameter | Value |
|---|---|
| Dataset | Boston (n=506) |
| Kernel | RBF basis (Φ∈ℝⁿˣⁿ), **fixed scalar lengthscale NOT specified** |
| Contamination | 0%, 5%, 10%, 15%, 20%, 25%, 30% |
| Split | 20% test |
| Trials | 20, ±1σ |

### Synthetic (§5.1, Fig 3)
| Parameter | Value |
|---|---|
| n=500, d=50, n_test=1000 | xᵢ∼N(0,I); θⱼ∼N(0,1) for j∈S |
| Contamination | ρ=0.2, m=10, |S|=0.2·d, σ=0.2 (default) |

### NN / Crowd Counting (§5.4, Fig 5)
| Parameter | Value |
|---|---|
| Dataset | ShanghaiTech part B (n=716) |
| Features | DINOv2-ViT-S/14 (d=384), penultimate layer, mean aggregation |
| Target | z=log(1+y) |
| Split | 80/20 |
| Contamination | Effective 20% (ρ_pool=0.4, ρ_out=0.5) |
| Noise scales | σ_in=0.0, σ_out=0.45 |

---

## 5. Official Repository Inspection

**Repo:** https://github.com/alextimans/robust-sbl  
**HEAD:** 58908b8 — "initial README (code to come)"  
**Commits:** 2 (initial + README), **no tags, no stashes, no other branches**

| Item | Status |
|---|---|
| Experiment scripts | ❌ |
| Config files | ❌ |
| Core SBL algorithm implementations | ❌ |
| Baseline implementations | ❌ |
| Data loaders | ❌ |
| Requirements/env specification | ❌ |
| Run scripts (Makefile/shell) | ❌ |
| Precomputed results/checkpoints | ❌ |
| README states | *"Experiment code and instructions will be updated here shortly"* |

**Verdict: The official repository contains no executable code whatsoever.** Only README.md, LICENSE, .gitignore.

---

## 6. Reproducibility Gaps

| Gap | Severity | Notes |
|---|---|---|
| Official repo has NO code | 🔴 Critical | Prevents any source-level verification |
| Homoscedastic RMSE not reported | 🟡 Medium | Claimed % reductions cannot be independently checked |
| RBF kernel lengthscale not specified | 🟡 Medium | Affects kernel regression (Fig 4, Tables 6–7) |
| Random seeds not specified | 🟡 Medium | 10/20 trials use seeds but unreported |
| Damping η values per method not specified | 🟡 Medium | Wide range [5e-4, 2e-2] |
| ℓ₁-IRLS baseline ambiguity | 🟢 Low | Each method may use its own homoscedastic baseline |

---

## 7. Reproduction Feasibility

| Scale | Scope | Est. effort | Feasible now? |
|---|---|---|---|
| Scaled test | Energy + EM only, 10 trials | ~1 hour CPU | ✅ Yes — implement Algorithm 1 from appendix |
| Full tabular | 9 datasets, 5 SBL methods, 5 baselines, 10 trials | ~3–5 days GPU | ⏳ Needs solver implementations |
| Full RVM | Boston, 7 contamination levels, 4 methods, 20 trials | ~1–2 weeks CPU | ⏳ Needs RVM kernel setup |
| Full NN | ShanghaiTech + DINOv2, 10 trials | ~1–2 days GPU | ⏳ Needs DINOv2 + data |
