# Matched Training Comparisons

Reference for `training-experiment-methodology`. Rules for running architecture, optimizer, precision, and data comparisons whose results are meant to be interpreted.

## 1. Prove compared runs differ only in the studied variable
State the compared runs' initial trainable-parameter digest (including randomly initialized LoRA `A` tensors), RNG digest, batch-plan fingerprint, schedule horizon, and seed, and verify they match before reading a result. Identical base probes and seeds do not prove identical adapter initialization. If a digest was omitted, disclose the missing control and label the contrast nominally matched rather than rerunning to manufacture retrospective evidence. When every criterion of a comparison fails at once, suspect the comparison harness before the method under study.

## 2. Measure every metric's reference on the population being judged
Never hardcode an entropy floor, baseline, or reference constant across splits. Compute it per population at runtime and state which population each excess is against. Guard mechanically with unit tests rejecting hardcoded floor literals.

## 3. Validation selects, held-out evaluates once
`training -> validation NLL/metric selects checkpoint -> restore it -> held-out evaluated once`.
Make held-out peeking structurally impossible (the training/selection function takes no held-out argument). Freeze configuration and selection rules before fresh-seed replication; never pick the best seed post-hoc. Reclassify inspected holdouts as retrospective development material when repairing a benchmark; regenerating entity values does not undo task-family exposure. Classify trajectory status by **best-so-far staleness**, never by windowed mean improvement (a worsening curve has negative mean improvement and falsely reads as converged). Treat "converged" as a stopping condition, never proof of convergence.

## 4. Keep step ceilings independent of LR schedule
Decouple cosine/WSD decay horizon from `max_steps` and include a non-zero decay floor (`min_lr_ratio`) so raising the ceiling does not silently alter the learning rate. Compare runs of different lengths by progress fraction, not absolute steps.

## 5. Keep determinism and numerical precision independent
Never bundle TF32-off into deterministic execution. Run the 2x2 matrix (`deterministic | relaxed` x `IEEE FP32 | TF32`) in fresh processes with no concurrent GPU contention. Deterministic + TF32 (when bit-reproducible) is the preferred research arithmetic because tuned hyperparameters transfer directly to accelerated serving.

## 6. Verify resume equivalence & gated deterministic replay
Compare `run N steps` against `run N/2 -> save -> fresh process -> load -> run N/2` and require identical final parameter digest, optimizer digest, loss sequence across the boundary, and final metrics (restoring model, optimizer, scheduler, all four RNG states, sampler cursor, global step, and convergence history). Serialize optimizer state by stable parameter name or declared group/index order (never sort raw tensor keys, which triggers elementwise comparison failures), dry-run digest+reload with two differently shaped parameters, and verify first-half LR traces match before comparing checkpoint state. Move loaded RNG byte tensors explicitly to CPU before `set_rng_state` (calling `torch.cuda.init()` before `set_rng_state_all` if CUDA RNG was saved), and preserve the original total schedule horizon rather than inheriting segment length.

When substituting bit-reproducible replay for a saved checkpoint, require matching initial parameter fingerprint, batch-plan fingerprint, and recorded metric at step N; exclude failed gates from summaries. Never pool edited-weight and pristine-weight traces in one parity gate — split parity populations by the parameter state that produced each trace.

## 7. CPU dry-runs, leakage boundaries, fixed mixtures & supervision classes
- Dry-run every comparison harness on CPU with trivial steps before spending GPU/Colab units.
- Key splits by underlying example/group/episode/family via stable hash (not RNG) and keep exact-text matching as a secondary guard. Freeze evaluation sets against the largest training superset first.
- Keep mixture composition fixed across data-size rungs (strict nested subsets per family) and report both row counts and realized input/supervised target tokens by source. Audit exact rendered duplicates within validation as well as across splits (disclose and run a separately labeled deduplicated sensitivity analysis rather than silently switching winners).
- Keep supervision classes explicitly labeled (`exact synthetic posterior`, `continuous probability`, `human annotation distribution`, `hard label`, `teacher distribution`).
