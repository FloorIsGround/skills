# Theoretical Rate and Regime Audit

Use this checklist when a reproduction challenge summarizes theorem rates, calls two bounds “matching,” or asks for an asymptotic numerical check.

## 1. Recompute source numbering

Do not trust theorem/lemma numbers copied into the challenge prompt. Resolve the accepted or otherwise authoritative manuscript version, then recompute numbering from the rendered PDF and source ordering. Record both the prompt citation and the actual citation. A claim can be correct in substance while pointing to a definition or an adjacent theorem.

## 2. Test “matching” literally

Write upper and lower rates side by side with every parameter and regime:

- upper: `O(f(D,M,k,...))`;
- lower: `Omega(g(D,M,k,...))`;
- construction restrictions, e.g. `D=kp`, `p<=k-1`;
- any relation between `M` and `k`.

Call rates matching only if their dependence agrees under the same parameter regime, up to constants or explicitly accepted logarithmic factors. For example, `O(M/sqrt(D))` and `Omega(k/D)` are not matching in the depth exponent without an additional parameter relation. Prefer the manuscript’s weaker wording (“close lower bound”) when that is what it says.

## 3. Separate theorem evidence from numerical evidence

A theorem proving `Omega(1/p)` does not imply the measured quantity “approaches `C/p`.” If numerics show slope near `-1` and nearly constant `p * excess`, report two distinct statements:

1. **Theorem:** a one-sided `Omega(1/p)` lower bound under its hypotheses.
2. **Numerical observation:** the tested estimator/family behaves like `C/p` over the measured range.

Do not let a plot title silently upgrade a one-sided theorem to `Theta(1/p)`.

## 4. Make every plotted point theorem-compatible

When a theorem restricts `p<=k-1` but an asymptotic plot sweeps `p` far beyond the fixed-k simulation range, explain the family being plotted. For each plotted `p`, either:

- choose a construction member with `k>=p+1` and state the resulting `D=kp`; or
- label points beyond the theorem regime as extrapolative and exclude them from theorem-verification language.

Keep direct sequential simulations at fixed listed `k` separate from an idealized estimator curve that varies the construction member with `p`.

## 5. Reconcile all counts

Trace every poster/logbook count to raw outputs and define what it counts:

- total agent stages;
- number of end-of-pass checkpoints;
- dimensions or seeds;
- asymptotic grid points;
- Monte Carlo samples per seed.

Do not place values such as “992 stages,” “59 checkpoints,” and “p through 4096” together without explaining their different experiments.

## 6. Audit theorem preconditions at the proof step

Check for implicit non-vacuity requirements introduced by the proof. Example: a proof partitioning a path into `floor(D/M)` blocks needs `D>=M`; if the theorem statement omits this, report it as an implicit scope condition rather than silently applying the formula outside the proof’s regime.

## 7. Poster/logbook wording gate

Before publication, search the derivative artifacts for:

- “matching,” “tight,” “approaches,” “proves,” and “reproduced”;
- theorem/lemma numbers;
- parameter symbols reused with different meanings;
- plot titles that overstate one-sided bounds;
- unexplained run/checkpoint/sample counts.

Require a source citation and evidence boundary beside every headline rate. A gate-passing layout is not a scientific-fidelity pass.
