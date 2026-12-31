---
name: paper-claim-audit
title: Paper Claim Audit
author: FloorIsGround
description: Systematically audit empirical claims in research papers — extract table/figure values, cross-verify claimed metrics, inspect official repositories for code presence, catalogue experimental protocols, and produce a reproduction-ready audit memo. Use when the task is "verify Claim N against the paper/the authors' repo", "check if this result is reproducible", "audit Table X values", or "find reproducibility gaps before attempting a full reproduction".
trigger: "User says: verify/audit/check/reproduce Claim N; check reproducibility; audit Table/Figure values; verify claimed metrics; inspect repository for code"
tags:
  - paper-audit
  - reproducibility
  - empirical-verification
  - icml-repro
---

# Paper Claim Audit Methodology

## Before Starting

Load `paper-claim-audit` for the methodology, then immediately:

1. **Navigate to the reproduction workspace** (e.g. `~/Desktop/reproductions/<paper-slug>/`)
2. **List what's available**: paper PDF/txt, official repo, arxiv metadata, challenge README
3. **Set up a task list** with `todo` — the audit decomposes cleanly into 5 phases below

## Phase 1: Claim + Value Extraction

For each claim being audited:

- Read the claim **and its surrounding context** carefully to understand the precise assertion
- Locate the primary table(s) and figure(s) supporting the claim
- **Extract ALL primitive values** (RMSE, NLL, ESS, accuracy, etc. with error bars)
- Note the number of trials/random seeds and the metric definition (e.g. "improvements over homoscedastic SBL counterparts are shown as (−x%)" — what does x mean exactly?)
- Record the exact wording from the paper's column headers and footnotes — these often encode subtle methodological choices

**Pitfalls:**
- Papers may mix relative and absolute metrics without explicit labels. Check column headers carefully.
- "Improvements" can mean hetero − homo or (hetero − homo)/homo — verify the formula from the caption text.
- Error bars may be ±1σ or ±2σ or 95% CI — paper rarely states this explicitly; note the ambiguity.
- Table footnotes sometimes contradict the caption — check both.
- **"Up to X" scope trap:** When a paper claims an "up to N×" improvement (e.g., "up to 20× MAC reduction"), determine whether the claim is **module-level** (one specific sub-component vs its equivalent) or **system-level** (end-to-end model vs model). Compute both the module ratio AND the total system ratio; report both with explicit scope labels. A "20×" claim at the module level that is only "5.65×" end-to-end is not false but needs qualifying notes.
- **Comparator-specific framing:** When a paper claims to outperform "prior SOTA by X%", identify (a) the specific named comparator, (b) whether a stronger competitor exists in the same table (even if not called out in the claim), and (c) report BOTH the absolute percentage-point difference AND the relative % difference to the named comparator AND to the actual best available competitor. A "+16%" claim against a designated baseline may be technically correct while the real margin over the next-best method in the table is only +1.3 pp.
- **Revision-stale prose:** Accepted revisions may add stronger rows or new datasets while leaving the surrounding v1 sentence unchanged. Compare the named comparator and aggregation scope against the accepted-version table; if they no longer match, label the prose stale and show the v1→accepted-version change.
- **Aggregation-scope trap:** Reconcile the claim's stated population with the primitive rows actually averaged. If a claim says “across four action datasets” but its printed mean comes from a three-dataset table while the fourth dataset appears elsewhere, compute and report both means. A table-local mean can be arithmetically correct yet fail the supplied claim's broader scope.
- **Efficiency evidence types are not interchangeable:** Keep asymptotic ratios, module operation/MAC counts, whole-model GMACs, accelerator cycle counts, and measured wall-clock latency in separate rows with separate verdicts. A 60× `D²/(D log D)` ratio or 64× FPGA cycle ratio does not establish a universal 20× framework-runtime speedup.

## Phase 2: Numerical Verifiability Check

For claimed relative improvements:

- **Back-compute the implied baseline** from the claimed percentage using: `baseline = reported_value / (1 + Δ%/100)`
- **Check self-consistency**: if multiple methods all claim improvements over "the homoscedastic counterpart," the back-computed baselines should cluster. Large deviations (>10% from cluster mean) signal:
  - Different methods used different baselines
  - A mathematical inconsistency in the claims
  - A mislabeled baselines in the caption

- **Edge cases to flag**: 
  - ℓ₁-IRLS often uses its own baseline (different optimization procedure) — this can inflate claimed reduction
  - Gradient-based methods on small datasets may over-sparsify (anomalous ESS values)
  - Methods with "none" improvement guarantee (per paper's own Table 2) may not have monotone convergence

- **Report**: which methods cluster, which ones deviate, and a plausible explanation for each deviation.

**Reusable script:** `scripts/backcompute-baselines.py` — edit the `TABLE_DATA` dict with your extracted values and run it for an automated self-consistency check. Place it in the workspace and invoke via `python backcompute-baselines.py`.

## Phase 3: Experimental Protocol Catalogue

Exhaustively find and document every methodological parameter from paper + appendix:

| What to find | Where it typically lives |
|---|---|
| Dataset names, sizes (n,d), sources | §5.x body, App D |
| Train/test split ratio | §5.x body |
| Preprocessing (standardization, transforms, target selection) | §5.x, App D |
| Contamination procedure (rate, amplitude, distribution) | §5.x, App D |
| Feature engineering (RFF dim, kernel type, lengthscale) | §5.x |
| Baseline implementations (library, version, config) | App D (§D.2) |
| SBL hyperparameters (init values, damping, clipping, convergence) | App D (§D.1) |
| Number of trials and random seeds | Table caption, §5.x |
| Any "not specified" parameters (seeds, lengthscales, damping per method) | Note explicitly as gaps |

**Pitfall:** Papers often scatter protocol details across 3–4 locations (body + appendix footnotes + table captions + algorithm pseudocode). You must read all of them for each experiment.

## Phase 4: Official Repository Inspection

Clone and inspect the authors' repo **systematically**:

```bash
cd <workspace>/official-repo
git log --oneline --all
git branch -a
git tag
git stash list
git status
git ls-files | wc -l  # count tracked files
find . -not -path './.git/*' -type f | head -50  # list all files
```

For each experiment type referenced in the paper, check for:
- Experiment scripts / notebooks (`.py`, `.ipynb`)
- Configuration files (`.yaml`, `.json`, `.toml`, `.cfg`)
- Data loaders / preprocessing code
- Core algorithms (SBL solvers, baselines, metrics)
- Requirements / environment specifications
- Reproducibility / run scripts (Makefile, shell scripts)
- Precomputed results or checkpoints

**Report template:**

| Item | Present? |
|---|---|
| Experiment scripts | ✅/❌ |
| Config files | ✅/❌ |
| Core algorithm implementations | ✅/❌ |
| Baseline implementations | ✅/❌ |
| Data loaders | ✅/❌ |
| Requirements/env | ✅/❌ |
| Run scripts | ✅/❌ |
| Precomputed results | ✅/❌ |

## Phase 5: Reproduction Memo Synthesis

Produce a markdown memo at `<workspace>/Empirical_Memo.md` containing:

1. **Primitive values** — tables of all extracted values
2. **Recomputation results** — back-computed baselines, self-consistency analysis, anomalies flagged
3. **Support/sparsity ranges** — min/max ESS values across methods, with interpretation
4. **Protocol details** — full catalogue table with all parameters
5. **Repo inspection** — findings table
6. **Claim-by-claim assessment** — ✅/⚠️/🔴 with reasoning
7. **Reproducibility gaps table** — severity-coded
8. **Next steps for full reproduction** — ranked by feasibility

**Style rules:**
- Tables with column alignment and dashes
- Numerical precision consistent with paper (match their decimal places)
- Anomalies flagged with ⚠️ or 🔴
- Severity scale: 🔴 Critical (blocks reproduction) > 🟡 Medium (significant uncertainty) > 🟢 Low (minor)

## Phase 6: Mathematical / Theoretical Claim Audit

Use this phase when the claim involves **equations, derivations, update rules, objective functions, or terminology** — not empirical values. Trigger signals: "verify Eq. X", "check the derivation of", "audit Claim N against the paper's equations", "is this formula correct", "independently recompute".

### 6a. Terminology Audit

Before engaging with any math, audit the paper's terminology for internal consistency:

- **Variance vs Precision**: Check each parameter's definition. `λ_i` as `N(0, λ_i)` means λ is a **variance** — is this consistently used throughout (prior type `InvGamma`? gradient wrt λ? sign of derivative?). `γ_j` as `N(0, γ_j⁻¹)` means γ is a **precision** (prior type `Gamma`?). Flag if the paper swaps between these conceptually.
- **Conjugacy claims**: When a paper claims "preserves conjugacy," determine the precise scope:
  - Is it Gaussian-on-Gaussian conjugacy for the weight posterior? (Likelihood Gaussian + prior Gaussian → posterior Gaussian regardless of diagonal noise structure.)
  - Is it Gamma/InvGamma conjugacy for the hyperparameter conditionals? (Standard in SBL, not novel.)
  - Would a reader misinterpret "conjugacy" as "full joint posterior is closed form"? If so, flag the subtlety.
- **Symmetry claims**: When the paper claims symmetric treatment of two parameter classes (e.g. γ and λ), check whether they use the same *type* of parameterization (both precisions, both variances) or inverted types (one precision, one variance). "Symmetry" may hold structurally but not terminologically.

### 6b. Equation Anchoring

For each claimed update, objective, or identity:

1. **Locate the equation** in the paper — note section number, equation number, page number
2. **Trace every dependency** — does the claimed result depend on earlier equations? Are those earlier equations provided?
3. **Check variable definitions** — are all symbols defined before first use? Do any overloadings exist?
4. **Note implicit assumptions** — e.g. "flat hyperpriors" (p(γ) ∝ 1), "uninformative" priors, "standard matrix identities" (Woodbury, matrix determinant lemma)

### 6c. Derivation Re-derivation (from First Principles)

For each claimed update rule or objective form, independently re-derive:

**For EM updates:**
1. State the complete-data log-likelihood: `log p(y, θ | γ, λ) = log p(y | θ, λ) + log p(θ | γ)`
2. Write the E-step: `q_t(θ) = p(θ | y, γ^t, λ^t)` — verify this posterior is Gaussian with correct moments
3. Write the M-step objective: `Q(γ, λ) = E_{q_t(θ)}[log p(y, θ | γ, λ)]`
4. Take partial derivatives: `∂Q/∂γ_j`, `∂Q/∂λ_i`
5. Solve first-order conditions and verify the closed-form solution
6. **Compare with paper**: does the paper's expression match? If the paper omits intermediate steps, note what was skipped.

**For MacKay / fixed-point updates:**
1. Start from the marginal likelihood objective: `L(γ, λ) = log|Σ_y| + y^T Σ_y⁻¹ y`
2. Compute `∂L/∂γ_j` and `∂L/∂λ_i` using matrix calculus (trace identities, Woodbury)
3. Set to zero and solve
4. Verify the paper's fixed-point formulation matches the stationarity condition
5. **Compare with EM**: at a fixed point, the MacKay and EM γ_j updates should be algebraically equivalent. Verify this. If they differ structurally, flag it.

**For IRLS updates (ℓ2, ℓ1):**
1. State the surrogate (upper-bound) objective used by the paper
2. For each parameter, isolate the terms that depend on it in the surrogate
3. Minimize: set partial derivative to zero and solve
4. **Compare with EM/MacKay**: for ℓ2-IRLS, the λ_i update should reduce to the same form as EM via Woodbury identity. Verify. For ℓ1-IRLS, the forms are structurally different (square-root vs additive) — confirm the paper acknowledges this.
5. Check convexity of subproblems: is the surrogate separable in each parameter? Is the θ subproblem closed-form or does it require an inner loop?

### 6d. Cross-Method Algebraic Consistency Audit

This is the key integrity check that empirical-only audits miss:

| Check | What to verify |
|---|---|
| EM λ_i vs MacKay λ_i | Should be identical (same stationarity condition) |
| EM γ_j vs MacKay γ_j | Should be equivalent at fixed point (EM × γ_j rearrangement) |
| ℓ2-IRLS λ_i reduces to EM form | Should via Woodbury: `λ_i²·[Π_y]_{ii} = λ_i - q_i` |
| ℓ1-IRLS λ_i form | **Should differ** from EM (square root vs additive) — verify paper acknowledges this |
| Homoscedastic limits | Do heteroscedastic updates reduce to familiar forms when Λ = λI? |

### 6e. Influence / Interpretation Verification (if applicable)

When the paper connects a closed-form update to an interpretable quantity (e.g. λ_i ↔ LOO residual):

1. Verify the base identity (e.g. leverage `h_i = (1/λ_i)·x_i^T Σ_θ x_i`)
2. Verify the claimed approximation (e.g. Taylor expansion of LOO residual)
3. Check whether the connection is **derivational** (the update is derived from the interpretation) or **analogical** (the update structurally resembles the interpretation)
4. Flag if an analogical connection is presented without qualifiers

### 6f. Evidence Memo Structure

Produce a markdown memo with these sections:

```markdown
# Evidence Memo: Audit of Claims X & Y

**Paper:** [arxiv id, title]  
**Source text:** [path to paper.txt/pdf]  
**Date:** [date]

---

## Preliminaries: Terminology Audit

### λ_i: Variances, NOT Precisions

| Location | Statement | Correct? |
|---|---|---|
| [section] | [quote] | ✓/✗ |

### "Preserving Conjugacy": What It Means and Whether It Holds

[Two-level analysis: Gaussian conjugacy for θ + conditional conjugacy for hyperparameters]

---

## Claim N: [description]

### Na. [Specific sub-claim, e.g. "EM update for λ_i"]

**Paper's result (Eq. X, page Y):** [exact equation]
**Independent recomputation:** [step-by-step]
**Result:** ✓ / ⚠️ / ✗

### Nb. [Next sub-claim]

...

### Claim N — Overall Verdict

| Sub-claim | Paper correct? | Notes |
|---|---|---|
| [sub-claim] | ✓/⚠️/✗ | [explanation] |

---

## Independent Re-derivation Summary

### EM Updates
**γ_j:** [exact form] — Derivation: ... ✓
**λ_i:** [exact form] — Derivation: ... ✓

### MacKay Updates
...

---

## Summary of Findings

### What is Accurate
- bullet list

### What is Nuanced or Could Be Clarified
- bullet list

### Potential Overstatements Identified
- bullet list
```

**Style rules for theoretical audit memos:**
- Use exact equation references (section, equation number, page)
- Show derivative computations explicitly (not just "compute derivative")
- Quote the paper verbatim before re-deriving
- Use ✓/⚠️/✗ verdicts per sub-claim
- Distinguish between "mathematically correct" and "could mislead casual reader"

## Phase 7: Asymptotic Theory Reproduction Without Official Code

Use this phase when a paper's main evidence is a limiting theorem or threshold formula and no implementation is available.

1. **Build an evidence ladder before coding.** Keep these levels distinct in every table, plot, and verdict:
   - definition/moment check;
   - direct numerical evaluation of a published formula;
   - reduced or effective-noise proxy;
   - finite-dimensional algorithm/state-evolution reproduction;
   - independent information-theoretic optimization.
   Never let a lower rung inherit the language of a higher one.
2. **Pre-register asymptotic invariants.** Record the predicted exponent, prefactor, fitting window, normalization, and theorem preconditions. Fit only after the raw curve is saved.
3. **Treat exact cancellations as a numerical hazard.** If an exponent is defined by the first nonzero Gaussian/Hermite moment, compute low-order moments with adaptive integration or analytic identities. For nonsmooth activations, split quadrature at every cusp or discontinuity. Unsplit Gauss-Hermite can create a spurious low-order moment and a convincing but false slope.
4. **Verify constants as well as powers.** Normalize the numerical threshold by the theorem's full asymptote and require the ratio to approach one. Independently rescale nuisance/noise variance to check printed prefactors; an exponent can be correct while a manuscript constant is not.
5. **Audit proof sketches against appendices.** Check inverse placement, squared coefficients, factorial conventions, variance powers, inequality exponents, and overlap-versus-error definitions. Classify discrepancies as source-formula issues unless they propagate to the theorem or measured scaling.
6. **State computational scope literally.** A lower bound for AMP/first-order methods is not an unconditional lower bound for every polynomial-time algorithm. A spectral upper bound plus first-order lower bound establishes optimality only in that stated framework.
7. **Preserve failed numerics only when diagnostic.** If a quadrature choice produces a biased intermediate result, retain it only with a clear correction note and regenerate every final artifact with the corrected method.

A reusable checklist and reporting schema are in `references/asymptotic-theory-reproduction.md`. A worked 5-experiment synthetic-data reproduction (BCE orthogonality, KL decomposition, depth scaling, lower bound, protocol comparison) with all formulas, data generation, seeds, regression diagnostics, fitting windows, and evidence limits is in `references/no-code-numerical-reproduction.md`.

8. **Audit derivative artifacts before publication.** Once the raw report is correct, independently verify every poster/executive-summary number, scope word, theorem boundary, runtime label, and visual emphasis against the authoritative outputs. Numeric agreement does not rule out communication-level overclaiming. Finish this review before pinning the final poster; if corrections arrive later, regenerate, re-gate, version, republish, and verify all derivative artifacts. See `references/reproduction-artifact-fidelity-audit.md`.

### Related reference files

The `references/` directory under this skill contains worked examples and reusable checklists (run `skill_view(name='paper-claim-audit')` and check the `linked_files` dict to see all available files):
- `reproduction-memo-example.md` — empirical audit (Tables, protocol, repo inspection, back-computed baselines)
- `theoretical-audit-example.md` — mathematical/theoretical audit (derivations, terminology audit, cross-method algebraic consistency checks)
- `asymptotic-theory-reproduction.md` — no-code asymptotic threshold reproduction, cancellation-safe quadrature, and evidence-scope labeling
- `no-code-numerical-reproduction.md` — worked 5-experiment synthetic-data reproduction for ICML 2026 paper #30204 (networked binary classification), covering identity checks, rate scaling regressions, protocol comparisons, and the independent-Gaussian pitfall
- `reproduction-artifact-fidelity-audit.md` — post-analysis audit for poster/executive-summary numbers, scope language, runtime semantics, visual emphasis, and correction/versioning workflow
- `theoretical-rate-and-regime-audit.md` — prompt/source numbering reconciliation, literal “matching-rate” tests, theorem-compatible asymptotic sweeps, and separation of one-sided bounds from measured `C/p` behavior

## Verification

Before finishing, confirm:
- [ ] Primitive values extracted match paper exactly (re-check against source)
- [ ] Back-computed baselines computed with correct formula
- [ ] Self-consistency analysis done per dataset, not just pooled
- [ ] All experimental parameters catalogued, with gaps explicitly noted
- [ ] Repo inspected via git (not just `ls`) — checked branches, tags, stashes, file count
- [ ] *For theoretical audit only:* Each derivation independently re-derived (not copied from paper)
- [ ] *For theoretical audit only:* Cross-method algebraic consistency verified (EM ↔ MacKay ↔ ℓ2-IRLS)
- [ ] *For theoretical audit only:* Terminology audit completed (variances, precisions, conjugacy scope)
- [ ] *For theoretical audit only:* Interpretation claims flagged as derivational vs analogical
- [ ] Every poster/executive-summary number traced to an authoritative raw output
- [ ] Scope wording distinguishes direct formula evaluation, proxy, finite-dimensional algorithm, and information-theoretic evidence
- [ ] Runtime labels match the timer actually measured (script wall time is not called kernel time)
- [ ] Independent artifact-fidelity review completed before final publication, or corrected artifacts were regenerated/versioned/republished
- [ ] Memo written to disk at standard location
- [ ] Task list marked complete
