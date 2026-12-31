# Asymptotic Theory Reproduction Without Official Code

Use this reference when the paper's central claims are limiting exponents, thresholds, or state-evolution formulas rather than benchmark tables.

## Evidence ladder

Assign every result one level and print the level beside it:

| Level | What was actually done | Permitted wording |
|---|---|---|
| A | Definition or moment recomputed | “definition verified” |
| B | Published closed-form/integral evaluated independently | “formula numerically reproduced” |
| C | Effective-noise or asymptotic reduction evaluated | “mechanism-level proxy supports” |
| D | Finite-dimensional algorithm or state evolution run | “algorithmic behavior reproduced” |
| E | Independent information-theoretic/free-energy optimization | “statistical threshold reproduced” |

Never call Level C a finite-dimensional experiment, and never infer Level E from a theorem read-through alone.

## Pre-registration table

Before computing, fill this table for each claim:

| Field | Value |
|---|---|
| Exact theorem/result and assumptions | |
| Control parameter and limiting direction | |
| Predicted exponent | |
| Predicted prefactor | |
| Normalized ratio expected to approach 1 | |
| Proposed fit window and minimum points | |
| Direct result or proxy? | |
| What would falsify the claim numerically? | |

Save raw values before fitting. Report the fit window, slope, intercept, and R-squared; do not tune the window until the desired exponent appears.

## Cancellation-safe Gaussian moments

When an exponent is the first nonzero moment

`mu_b = E[sigma(Z)^b h(Z)]`, with `Z ~ N(0,1)`,

small quadrature bias can change the inferred exponent.

1. Compute the first several moments with adaptive integration or an analytic identity.
2. Split the integral at every cusp, jump, clipping point, or piecewise boundary of `sigma`.
3. Use a tolerance tied to the natural moment scale, not an arbitrary absolute threshold.
4. Cross-check expected zeros from parity or orthogonality.
5. Only then infer the first nonzero order.

### Important pitfall

Standard unsplit Gauss-Hermite quadrature converges slowly for activations containing `abs`, clipping, signs, or other nonsmooth pieces. It may return a stable-looking nonzero lower-order moment and produce a plausible but incorrect asymptotic slope. Splitting at the cusp turns each panel smooth and usually restores the correct cancellation at modest order.

## Conditional-density threshold integrals

For formulas of the form

`T^{-1} = E_Y[(E[h(Z) | Y])^2]`, with `Y = sqrt(lambda) sigma(Z) + noise`,

use a deterministic procedure:

1. Build Gaussian quadrature nodes/weights for `Z`.
2. Evaluate the conditional-density numerator and denominator on a `Y` grid.
3. Choose `Y` bounds from weighted signal quantiles plus a documented noise-tail margin; verify endpoint integrands are negligible.
4. Integrate in float64 and chunk the `Y × Z` matrix if using a GPU.
5. Repeat at higher node/grid resolution on representative parameter values.
6. Fit the smallest-parameter tail only after convergence checks pass.
7. Evaluate `T / T_asymptotic`; exponent agreement without prefactor agreement is incomplete.

For nonsmooth activations, use split-panel normal quadrature for the latent variable rather than merely increasing unsplit Hermite order.

## Effective-noise reductions

When unlearned directions become Gaussian noise:

1. Derive the rescaling to unit noise explicitly.
2. Substitute the resulting effective SNR into the already-verified single-index threshold.
3. Check both the transformed exponent and every nuisance-variance power in the prefactor.
4. Label the output as an effective-noise proxy unless the actual multi-index algorithm/state evolution is run.

This rescaling is also a useful manuscript audit: a printed prefactor may have the right width/index exponent but the wrong noise-variance power.

## Source-formula consistency pass

Compare the theorem statement, proof sketch, and appendix for:

- missing inverses;
- coefficients that should be squared;
- factorial normalization changes;
- variance versus standard-deviation powers;
- a threshold exponent that contradicts the preceding expansion;
- overlap `m^2` confused with error `1-m^2`;
- upper/lower bounds with reversed qualitative sample-size dependence.

Record each discrepancy separately. Distinguish a local typesetting error from a flaw that changes the theorem or experiment.

## Computational-scope language

Use exact scope:

- “optimal among the analyzed AMP/first-order class” is not “hard for every polynomial-time algorithm”;
- a matching spectral construction is an efficient upper bound, not an information-theoretic result;
- a non-rigorous replica or symmetry ansatz must remain labeled non-rigorous even when its exponent matches numerics;
- an abstract-level unifying claim may be supported as synthesis while individual generalizations remain open.

## Reconciling delegated research with primary sources

Treat subagent summaries as leads, not evidence. Before incorporating any delegated finding:

1. Match the exact title, author list, arXiv/OpenReview identifiers, and venue entry against the locally downloaded PDF/LaTeX or authoritative metadata.
2. Require equation/theorem references to resolve in the actual source. A fluent summary about a different paper is a failed result, even if its topic sounds adjacent.
3. When sources disagree, prefer direct paper content and live authoritative metadata over search snippets, cached indexes, or subagent self-reports.
4. Record and discard misidentified delegated work rather than blending it into the memo. Do not let an unavailable OpenReview page overrule an accessible arXiv source with matching identifiers.
5. Recheck the final report and poster for contamination after late async results arrive; completion notifications can surface after the correct audit is already finished.

## Minimum verification suite

- Representative nonzero and exactly-cancelled moments.
- At least two resolution levels for each numerical integral.
- Slope recovery for two different exponent classes.
- Prefactor-ratio convergence.
- Any small matrix/eigenvalue claim stated in the appendix.
- Raw CSV plus machine-readable fit summary.
- Independent checksum/readback after remote execution.

## Deliverable order under a finite agent budget

1. Finish and verify the core computation.
2. Retrieve/checksum remote outputs and tear down paid resources.
3. Write the claim-by-claim report and clean artifact bundle.
4. Publish and read back the minimum required public deliverable while sufficient tool budget remains.
5. Add posters and other optional visual polish only after the public link and artifacts are verified; republish afterward if enhanced.

A locally complete report is not a completed public reproduction challenge when publication is an explicit requirement.

## Verdict template

For each claim report:

- **Verdict:** supported / partially supported / not supported / blocked.
- **Evidence level:** A–E from the ladder.
- **Observed result:** exponent, prefactor ratio, fit quality, or theorem inconsistency.
- **Boundary:** assumptions and computational class.
- **Missing evidence:** the next ladder rung required for a stronger claim.
