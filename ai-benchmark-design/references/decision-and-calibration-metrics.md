# Decision and Calibration Metrics

Depth for the distributional-output class: exact conventions, plus the reference, direction and
stopping rules that decide whether a calibration number means anything.

## Declare metric direction in one place

Encode direction in a registry — accuracy maximize; NLL, Brier and calibration error minimize;
magnitude of confidence gap minimize; counts and averages with no better-or-worse meaning marked
descriptive and refused as tie-breakers. An unregistered metric must raise rather than quietly
default to something plausible.

Why a registry instead of care: an inline direction table had accuracy tagged lower-is-better, so a
paired summary reported one side winning seven of eight pairs while the mean difference
simultaneously favoured the other. Two outputs contradicting each other is the only reason it was
caught; a quieter version of the same slip would have reached a report.

Three further rules for that layer:

- **A cross-check cannot catch a wrong registration.** Comparing per-pair win counts against the
  aggregate catches counts and aggregate computed by different logic, but an inverted rule makes both
  agree with each other while both are wrong. The declaration is the protection. Keep a test that
  pins this limitation, so the cross-check is never credited with protection it cannot provide.
- **Confidence gap needs both readings.** Keep the signed gap, because overconfidence and
  underconfidence are different errors, and judge calibration on the absolute gap. Judging the signed
  value calls a large underconfidence an improvement over a small overconfidence.
- **A gap delta is not a magnitude comparison.** Which run is closer to zero cannot be recovered from
  the difference of the two gaps; carry the per-side raw values and compare those.

## Reference values are population-specific

A proper score is interpretable only against the reference for the *same* population. Compute the
floor at runtime from the population being measured, and report excess = measured − floor alongside
its normalized form.

When splits have different target entropies, reusing a split's reference floor can misclassify even perfect training-set fit. Compute the reference from each evaluated population.

Tests that make this class of error fail loudly:

- a model whose predictions are exactly the targets must show excess zero (assert the closed form);
- using a neighbouring population's floor must be shown to move the value by more than the margin
  that would matter, so the test keeps protecting something.

Report the score on each population against its own floor, because fit and generalization are
different claims. Perfect training fit with a large held-out excess is memorization, not a fitting
failure, and the two must never be pooled into one "is it fitting" statement.

## Distributions over steps, not just averages

When instability is the question, report the distribution of the diagnostic: median, p95 and max of
the pre-clip gradient norm, the clipped-step fraction, and the extremes of any recurrent state
magnitude. A clip threshold is a candidate problem only if the bulk of the norms sits just above it;
norms far above it are a scale or parameterization matter. Use post-clip values nowhere — they equal
the threshold by construction and hide the instability being measured.

## Stopping and convergence bookkeeping

Track per cell: the best validation value, the step at which it occurred, the current value, and the
number of checkpoints since the last new best. A plateau sustained over several intervals is a
*stopping condition*, not a proof of mathematical convergence; name it that way in reports.

Keep the best-validation checkpoint in a separate file from the rolling checkpoint, so an
interrupted sweep still holds it, and restore it before computing any final metric.

Keep the thresholds that gate a decision — a clipping fraction, a fit margin — as operational gates,
and report the continuous quantities next to them. A model clipping 49% of steps is not
categorically different from one clipping 51%, so a verdict must not rest on which side of the line
it landed.

## Reporting checklist for a decision-output comparison

- candidate-count strata, never pooled
- binning scheme named with every calibration number
- NLL and Brier as the primary calibration read, with calibration error reported alongside and never
  alone
- signed and absolute confidence gap
- paired differences on matched item sets with the matching asserted by fingerprint, plus win counts
- mean ± standard deviation over runs, never the best run
- fit and generalization each reported against their own population's reference
- per-cell status: converged, still improving at the ceiling, diverged, or failing the optimization
  gate
