# Reproduction Artifact Fidelity Audit

Run this after the numerical report is stable and before the first public publication. It audits the *communication layer*—poster, executive summary, captions, artifact metadata—not just the raw calculations.

## Why this is separate

A result can be numerically exact while its presentation overclaims scope. Common failures include calling a mechanism-level proxy a direct reproduction, presenting an algorithmic threshold as the full statistical-computational result, or labeling total script elapsed time as GPU kernel time.

## Required audit

### 1. Number-to-source trace

For every number in the poster and executive summary, record the authoritative raw source and recompute any displayed rounding:

| Displayed item | Raw source | Check |
|---|---|---|
| moments/constants | raw CSV/JSON | value and rounding |
| fitted powers | fit JSON + raw curve | sign, fit window, prediction delta |
| runtime | timer definition in code/output | wall time vs kernel time |
| cost | provider ledger/change | observed vs estimated |

Do not infer a pure GPU-kernel duration from a generic `elapsed_seconds` field. Unless the code uses CUDA events or another kernel-only instrument, call it **experiment script wall time**, **GPU run time**, or **end-to-end experiment time**.

### 2. Scope-word audit

Search derivative artifacts for words such as `reproduced`, `verified`, `optimal`, `direct`, `full`, `algorithmic`, `information-theoretic`, and `proxy`. For each occurrence, compare it with the evidence ladder:

1. definition/moment check;
2. direct evaluation of a published formula;
3. effective-noise or asymptotic proxy;
4. finite-dimensional algorithm/state-evolution run;
5. independent information-theoretic optimization.

A lower rung must not inherit the wording of a higher rung. If only the optimal-AMP side is reproduced, say so adjacent to the figure and also state whether the information-theoretic side is separate, source-audited, or untested.

### 3. Theorem-boundary audit

For each verdict, ensure the boundary names the full theorem class, not merely one defining variable. Include relevant restrictions such as Gaussian design, high-dimensional limit, planted model, even activation, first-order/spectral framework, or ansatz/non-rigorous status.

### 4. Visual-semantics audit

Check that colors, bold rows, stars, and labels mean what readers will infer. A CSS class called `ours` should not highlight only a subset of equally reproduced rows. Rename highlights by their actual semantics (`nse-2`, `best`, `reference`, `proxy`) or apply them consistently.

### 5. Independent review timing

Launch an independent numerical/scope reviewer early enough that it finishes **before** the final poster is pinned and the public logbook is declared complete. Ask it to return exact file locations, raw-source comparisons, severity, and proposed wording. Do not treat “all numbers match” as the end of review; scope and runtime labels still require checking.

## Correction protocol

If the audit finds an issue after rendering or publication:

1. Patch the source report and all derivative prose, not just the poster.
2. Regenerate poster preview/PDF/embed and rerun geometry/style/final-PDF gates.
3. Visually inspect the revised render.
4. Mark the old public figure as superseded or unpin it; pin the audited revision.
5. Rebuild the clean bundle, create a new versioned artifact, update direct links/checksums, republish, and verify the rendered page.
6. Download the public bundle and compare its checksum locally.

Keep the audit memo with the poster sources so future readers can distinguish numerical verification from communication corrections.

## Worked example: ICML 2026 paper #30204

The full audit below was performed against a reproduction of a theory paper (networked binary classification). The workspace layout was:

```
reproductions/icml-2026-30204/
├── source/Classification_VS_Regression.tex   # Section 3: upper bounds
├── source/Lower_bound.tex                     # Section 4: lower bound
├── source/Preliminaries.tex                   # Section 2: protocol
├── source/main.tex, Abstract.tex, Appendix.tex
├── outputs/substantive/
│   ├── summary.json                           # authoritative aggregate metrics
│   ├── lower_bound.csv                        # 59 theorem checkpoints
│   ├── monte_carlo_aggregate.csv              # 13 p-values × 3 seeds
│   ├── monte_carlo.csv                        # raw per-seed CSV
│   ├── idealized_lower_curve.csv              # theorem's closed-form estimator
│   ├── lower_slopes.csv                       # per-k linear fits
│   └── ...
├── poster/poster.html                         # rendered poster
├── poster/GATE_REPORT.json                    # preflight + style + measure + polish
├── Evidence_Memo.md                           # claim-by-claim verdict text
├── hf_job_attempt.txt                         # HF Job failure record
├── logbook_after_cells.txt                    # Trackio logbook body
└── logbook_cells/*.md                         # individual claim cells
```

Note: the paper had no official code repository linked, so no `official-repo/` dir exists.
The upper bound `O(M/√D)` and lower bound `Ω(k/D)` are mathematical theorems, so
steps 1–3 in the evidence ladder (Phase 7) apply, not steps 4–5.

### Audit sequence

**1. Number-to-source trace.** For every numeric in the poster and memo, locate the authoritative raw output and verify the displayed rounding. This is the single most important check and should be the first one completed.

Example trace — tail slope:
- Poster shows: `−0.997767`
- Memo shows: `-0.997767`
- `summary.json`: `"tail_p_ge_128": {"slope": -0.9977674521988302, ...}`
- Verified independent recomputation from CSV: `-0.9977674521988302`
- Verdict: ✅ matches to 6 decimal places (poster rounds to 6 significant figures)

Example trace — max stationarity residual:
- Poster shows: `1.08e−8`
- `summary.json`: `1.0819462638311794e-08`
- Verdict: ✅ rounded correctly

Example trace — max excess/bound ratio:
- Memo shows: `0.00433798`
- `summary.json`: `0.004337979502507641`
- CSV data: `lower_bound.csv` row 1 bound_ratio = 11.313708498984761, excess = 0.049078635565942386, ratio = 0.0490786/11.3137 = 0.00433798 ✅

Every numeric in the poster and memo must have such a trace.

**2. Theorem-number reconciliation.** The source `.tex` files use `\newtheorem{theorem}{Theorem}[section]`, so numbering resets per section. Count all `\begin{theorem}`, `\begin{lemma}`, `\begin{definition}`, `\begin{restatable}` in each section file to determine canonical numbering:

```bash
cd source/ && grep -n 'begin{' *.tex | grep -E '(theorem|lemma|definition|proposition|corollary)' | sort
```

For this paper:
- `Classification_VS_Regression.tex` (Section 3) enumerates: Lemma 3.1, Def 3.2, Lemma 3.3, Lemma 3.4, Lemma 3.5, Lemma 3.6, Def 3.7, Theorem 3.8
- `Lower_bound.tex` (Section 4) enumerates: Lemma 4.1, Lemma 4.2, Lemma 4.3, Lemma 4.4, Theorem 4.5

The memo's original citation of "Theorem 3.7" was incorrect — it was referring to the upper bound theorem, which is actually Theorem 3.8 (Definition 3.7 is M-coverage). This is a known, already-corrected citation nit.

**3. Scope-word audit.** Search every derivative artifact for: "matching", "optimal", "reproduced", "verified", "direct", "full", "tight". Compare each against the evidence ladder.

Example — "matching":
- The challenge wording called the lower bound "matching"
- The paper's own abstract (Line 4 of `Abstract.tex`): says **"close lower bound"**, not matching
- Math check: Upper is `O(M/√D)` (exponent 1/2 in D), lower is `Ω(k/D)` (exponent 1 in D). These are different exponents.
- All artifacts correctly say "close lower bound" / "not matching" ✅

Example — "tight":
- The upper bound check on 59 cyclic-instance points gave max excess/bound ratio 0.00434
- All artifacts correctly note this validates the inequality but does not demonstrate tightness ✅

**4. HF Job blocker consistency.** When a GPU/cloud job failed, every artifact must tell the same story:
- `hf_job_attempt.txt`: "HTTP 402 Payment Required… Pre-paid credit balance is insufficient… No Job ID or Job URL was created"
- Memo: "Job creation failed before scheduling with HTTP 402… No Job ID or Job URL exists, and no GPU result is claimed"
- Poster: "HF T4: blocked pre-schedule (HTTP 402); local CPU complete"
- Logbook: "Creation failed before scheduling with HTTP 402… so there is no Job ID or URL and no GPU result is claimed"
- `summary.json`: `cuda_available=false`, `cuda_device=null`

Check that no artifact implicitly claims a GPU run happened. ✅

**5. Runtime-label audit.** Script wall time should not be called GPU time, kernel time, or experiment time:
- `summary.json`: `"wall_seconds": 8.304808855056763` — explicit "wall_seconds" key
- Memo: "8.3048 s" — correct
- Poster: "CPU: 8.3048 s" — correct
- Logbook: "completed in 8.3048 s" — correct
- README: mentions 8.3048 s — correct

All use wall-time language consistent with the timer. ✅

**6. D=kp formula consistency.** In `Lower_bound.tex`, the theorem states `D = kp` with `p ≤ k-1`. Verify every CSV row obeys this:
- `lower_bound.csv`: all 59 rows have D = k × p. Verified programmatically. ✅
- Poster: "at D=kp with p≤k-1" — correct ✅

**7. Claim-verdict cross-table.** Build a matrix of all five verdicts across all five evidence documents (memo, poster, 5 logbook cells) and check every cell matches:

| Claim | Memo | Poster | Logbook cell | Consistent? |
|---|---|---|---|---|
| Upper bound | ✓ substance, 3.8≠3.7 | ✓ substance, 3.8≠3.7 | ✓ substance, 3.8≠3.7 | ✅ |
| Lower bound | ✓ rate, not matching | ✓ rate, not matching | ✓ rate, not matching | ✅ |
| Orthogonality | ✓ | ✓ | ✓ | ✅ |
| KL decomp | ✓ | ✓ | ✓ | ✅ |
| Logit protocol | ✓ | ✓ | ✓ | ✅ |

This catches one-off wording drift between artifacts.

**8. Verdict format.**
- If any concrete blocker exists: "NOT READY: blocker at `<file>:<line>`"
- If no blockers: "READY TO PUBLISH ✅"
- Known corrections (already applied) are NOT blockers — they are evidence of diligent review

The verdict should always end with the number of blockers found (0 is the most common healthy outcome for a well-maintained reproduction) and a short rationale.
