# Architecture-aware neuron intervention validation

Use when nominal steering doses change little, a cross-model replication has different normalization, or a user requests a more discriminating manipulation experiment. This is a validation procedure, not evidence that a particular controller or personality effect works.

## 1. Audit the completed evidence before spending another inference round

1. Read the actual runtime, checkpoint configuration and reference implementation. Locate the selected intermediate coordinate, output projection, post-MLP operations and residual addition. Separate activation edits from weight edits and direct residual-vector steering.
2. Verify the raw-result hash and reconstruct counts from records and original generated token IDs. Resolve which exact prompt, position scope, signed dose, output cap and termination the user viewed. Read matched baseline/down/up completions; do not replace the user's self-introduction examples with a more dramatic creative-task example.
3. Extract actual delivered doses for those examples. Keep final-prefill-token measurements separate from trajectory medians and other token populations. Do not pool these into a single apparent strength.
4. If exact vectors were retained, reconstruct the local normalization on CPU using the checkpoint's learned gains, epsilon, dtype and cast order. Read just the needed parameter with `safetensors.safe_open(..., framework='pt', device='cpu')`; inspect the actual tensor key rather than assuming a universal module path. Run through the existing environment, for example `uv run --offline --no-project --python /absolute/to/project/.venv/bin/python python audit.py`.
5. Compare the reconstruction against the saved unmodified postnorm vector and report its error before interpreting a counterfactual curve. Hash-check vector files and write audit outputs outside the frozen experiment. A successful reconstruction validates that local calculation, not an unexecuted intervention or new generation.

**Decision:** if the response already followed a substantial delivered perturbation, investigate specificity, natural activation range, candidate selection and task sensitivity instead of diagnosing all subtle output as underdelivery. Correct dose accounting is necessary for attribution, not a guarantee of stronger semantics.

## 2. Define the three different notions of strength

For an intermediate vector `a`, selected output column `w`, residual `r`, and actual post-MLP operation `N`, use:

```text
m = W a
u = r + N(m)

nominal activation offset = signed_alpha * reference_norm / ||w||
actual local delivered ratio = ||N(W(a + delta*e_i)) - N(Wa)|| / ||u||
```

Specify whether `reference_norm` is a fixed calibrated median or a per-token local counterfactual. Per-token scaling is not a faithful replication of fixed-median scaling merely because both are residual-relative. Earlier steering can already have changed the current context; the local counterfactual is not the globally unsteered trajectory.

- **Nominal projected strength** concerns the output column before downstream normalization.
- **Measured delivered strength** concerns the actual downstream difference.
- **Targeted effective strength** is a request that needs an independently checked controller; recording the delivered value does not itself compensate for it.

Include learned anisotropic gains and normalization-induced direction changes. A raw output-column direction need not equal the direction of a finite normalized neuron edit.

## 3. Freeze a small comparison before looking for more effects

Define calibration, development and fresh evaluation groups separately. Treat all previously inspected examples and holdouts as exposed development material. Freeze a finite candidate inventory containing priority examples and a deterministic stratified comparison sample; freeze the dose/arm selection rule before fresh evaluation. Preserve all previous experiments and give any newly authorized round a separate immutable contract and shared resource ledger.

Compare methods that answer different causal questions:

- **Literal additive edit:** change one intermediate coordinate, preserve upstream gates and all other coordinates, and measure downstream delivery.
- **True zero-ablation:** set the coordinate to zero. A negative additive offset is not equivalent because it can overshoot zero and force a large opposite activation.
- **Natural-range clamp:** use calibration-only quantiles to constrain the coordinate. Report its achieved strength rather than pretending it matches a much larger perturbation.
- **Direct residual steering:** inject a neuron-derived direction after normalization, with same-strength fixed-seed random-direction controls. Label this as a different intervention, not a successful literal-neuron edit. Use more than one random direction for selected confirmation comparisons when feasible.

If proposing inverse calibration, preregister signed bounds, search/refinement limits, tolerance and unattainable/mismatch handling. Do not assume a nonlinear dose curve is monotonic or that every target is reachable. Validate coordinate quantization and real downstream matmul/normalization measurements before promoting this experimental arm to an effective-dose-matched comparison. CPU curves based on `m + delta*w` omit possible coordinate and matrix-multiply rounding and must be labeled estimates.

Compare methods on identical baseline contexts first. Separately report dose distributions during generation, where histories diverge. Keep prompt/decode coverage, templates, thinking settings, caps and decoder conditions matched except for explicit scope controls.

## 4. Gate implementation before the main matrix

Exercise zero-dose equivalence, single-coordinate cloning/locality, actual zero-ablation, signed changes, prefill/cached-decode coverage, cache isolation, hook cleanup after errors, finite logits and clean repeats. For a controller, include attained, saturated, unreachable and quantization-edge cases and reconcile recorded ratios with actual output differences. Test matched random-control strength on the real path. Treat fixture-only tests as fixture evidence, not model validation.

Reserve explicit time and token capacity for fresh confirmation, quality checks and closeout. Do not use the full allowance to screen more neurons or reset the budget when restarting a worker.

## 5. Decide from specificity and quality, not spectacle

Freeze observable hypotheses: warmth, technicality, lexical theme, task commentary, creative framing or claimed identity. Assess objective accuracy, task adherence, repetition, EOS and truncation separately. Word markers retrieve examples; they are not semantic prevalence labels. For thinking-aloud language, distinguish lexical priming and induced task commentary from faithful internal-reasoning claims.

Inspect full matched outputs, retain all counterexamples and use randomized condition labels when feasible. Compare recurrence across fresh prompt families against matched-strength controls. Exact repeats establish reproducibility, not independent family-level evidence. A large out-of-range intervention that consistently replaces the task with one theme demonstrates a perturbation effect, not necessarily natural feature semantics, personality or useful steering.

Return a method recommendation supported by delivered-dose evidence and the dose-quality tradeoff, or explicitly report which comparisons were null/inconclusive. Diagnose failed method assumptions rather than recasting a request for alternative approaches as a request to push harder. Recognize repeatable thematic takeover as conceptual influence while separately assessing natural feature semantics and task quality.

## 6. Trace architectural propagation when delivery does not explain behavior

- Separate token mixing from the FFN intervention site. Inspect both implementations before contrasting architecture names: a recurrent attention block can also contain short convolutions, and grouped-query attention can be shared by both models. Neither a model label nor a stable introduction establishes stronger identity training.
- Compare independently reset baseline and edited runs on IDENTICAL teacher-forced continuations. Once freely selected tokens differ, later hidden-state differences also reflect changed inputs and cannot isolate propagation of the original edit.
- Define position masks precisely and compare a final-prefill-position pulse, sustained editing and decode-only editing on a small frozen matrix. The last input position predicting the first completion token need not be the last user-content position.
- Capture mixer and FFN residual contributions through later layers, with measured magnitude and direction changes at common positions. Geometric survival or rotation is not itself proof of conceptual survival or erasure.
- Inspect actual cache/state objects and avoid aliasing. An edit after a layer's mixer cannot retroactively modify that mixer's already-written state on that forward pass; target/earlier state equality can be a discriminating negative control, while downstream state changes can mediate later predictions. Turn the edit off and continue identical tokens to test persistence.
- Measure actual final logits, baseline-token probabilities/ranks and distribution changes. Freeze tokenization-aware semantic contrasts before edited outputs; score multi-token alternatives as continuations when needed. Label intermediate logit lenses as approximate readouts, not causal semantic evidence.
- Use observed concept-versus-neutral activation contrasts and controlled single-coordinate donor patches when testing whether a native coordinate carries a proposed feature. Include neutral/shuffled donors; activation correlation and causal patch effects are distinct findings.
- Preserve the completed cohort and give additional tracing a prospective phase manifest, bounded forward/token/storage budget and explicit shared accounting. Inspect loader side effects before reusing it: initialization can overwrite old metadata even if inference hooks are read-only. Report tested explanations and unresolved assumptions rather than attributing a cross-model difference to architecture from propagation traces alone.

## 7. Separate normalization coupling and causal pathway hypotheses

- Decompose a finite pre-normalization coordinate edit into its projected-direction contribution and normalization-induced attenuation of the native FFN write. A matched-magnitude postnorm random vector does not reproduce both components. Test direction-only, attenuation-only and recombination controls on the actual model path, retaining BF16 cast/gain errors and explicit tolerances; do not present an algebraic identity as an executed control.
- Distinguish a single current decode-position edit after pristine prefill from effects requiring repeated prior editing. Compare natural token boundaries and disclose tied final logits; rare phrase starts and unchanged greedy text are weak semantic nulls.
- Define an attempted falsification as a precise hypothesis, causal estimand and prospective equivalence/effect threshold. Preserve outcomes that support the hypothesis. Between-model weight/training differences cannot identify an architecture effect by themselves.
- Distinguish restoring a downstream mixer output/state to its baseline value from deleting that mixer. Specify whether the incoming residual is preserved, and include no-op restoration, attention/FFN comparator paths and baseline-quality controls. A broken ablated model is not proof of convolution-specific suppression.
- Give newly authorized follow-ons their own deadlines and aggregate budgets, explicitly superseding historical no-more-inference instructions only for the new phase. Keep old contracts and exposed evaluation populations unchanged.

## 8. Screen clause-selective edits before native confirmation

This procedure tests a proposed selector; it does not establish that a particular layer, population readout or weight recipe works.

1. **Define the addressed event.** Specify whether the selector detects a request containing the target anywhere or the current output slot that may be changed. Include target-then-protected and protected-then-target clauses in the same answer; a request-wide positive bit cannot by itself authorize only one clause.
2. **Test read-position transfer on saved evidence first.** Evaluate the unchanged component and frozen threshold at each proposed read position, including any special-token boundary. Retain the generating weight state, token IDs and labels. A selector calibrated at the prompt header need not retain its calibration at the end of thinking or during a later clause; label this CPU counterfactual separately from a native forward.
3. **Freeze lexical and grammatical controls.** Pair different roles with identical current/next token IDs where available, include distinct grammatical forms for the target, and retain nonidentity predicates and pure-copy cases. Otherwise a projection can separate continuation tokens rather than the intended semantic roles. Treat already-inspected cases as development diagnostics, even when an earlier registration called them held out.
4. **Replay the composed payload, not just the decision margin.** Use the saved upstream gate, exact signed gains, cast order and downstream normalization. For a gated FFN, evaluate `SiLU(A) * B` rather than calling it a Boolean AND: a negative SiLU tail times a negative gate can produce positive leakage. Check positive references, finite coefficients, native variance parity, existing exact-zero exclusions and payload-relative preservation thresholds. A small private carrier does not imply a small final payload.
5. **Separate rejection, screening acceptance and native acceptance.** Freeze the construction events, threshold rule, candidate scope and decisive guards before computing a new reader. Preserve a failed screen rather than changing its threshold, layer or construction set after viewing the guard failures. A passing saved-vector screen only motivates a separately registered native test on the candidate's own trajectory; it does not prove unchanged continuations, generalization, ordinary capability preservation or checkpoint reload fidelity.
