# Reproducibility and Determinism Gates

How to establish that a training or evaluation harness reproduces, and that a comparison is actually
controlled, before any scientific claim rests on it.

## Mode split: science versus throughput

Keep two named configurations and never infer quality differences from the throughput one.

- **Research mode** — deterministic algorithms requested with errors rather than warnings, autotuning
  off, deterministic kernels, every RNG seeded. It costs wall-clock time and returns a drift smaller
  than any effect worth reporting.
- **Performance mode** — autotuning and reduced precision enabled, for latency, throughput and memory
  only. Its results are not reproducible, so a quality claim from it is valid only if independently
  replicated.

Precision and determinism are independent switches. Separate them and compare one at a time. Test
whether deterministic-plus-reduced-precision is itself reproducible: if it is, it is usually the
better research arithmetic, because hyperparameters tuned there transfer to the served path instead
of living in a separate numerical regime.

## Staged bisection: locate the first nondeterminism

Run each stage twice in **fresh processes**, compare bitwise, and stop at the first disagreement.

1. **init** — parameter digests, optimizer-state digests, every RNG state, batch-plan fingerprint.
   Differing here means the seeding or construction path is wrong and nothing downstream can be
   deterministic.
2. **forward only** — same weights, same fixed batch, eval mode then train mode; hash the loss,
   logits, pooled output, sequence output and any recurrent state.
3. **backward, no optimizer step** — hash gradients per tensor plus per-group aggregates. Forward
   matching while gradients differ places the cause in a backward or reduction kernel.
4. **one optimizer step** — parameter and optimizer-state digests. Forward and backward matching
   while parameters differ places the cause in the update.
5. **short trace** — one hash per step for forward output, gradients and parameters, so the first
   differing step *and* the first differing quantity are both identified.

Interpretation that matters: if every single-step stage matches and only the trace diverges, nothing
is wrong with any individual step. Divergence accumulates over repeated steps, which is the signature
of an occasionally differing path that training dynamics amplify. Record the mechanism as an
occasional nondeterministic forward-path difference amplified by training, and do not name a specific
kernel from a step number alone — provenance work has to identify the operation.

A ten-step trace proves the mechanism, not the scale. Confirm at the full step count before relying
on it.

## Acceptance criteria for a reproducibility claim

Predeclare these and require all of them across two fresh processes: identical initial parameter
digest, final parameter digest, optimizer-state digest, loss-sequence digest, batch-plan fingerprint,
validation loss, every reported metric, and divergence status. Equal final metrics alone are not
sufficient — they can coincide while the weights and the trajectory differ.

Hash raw tensor bytes rather than comparing floats. Iterate optimizer state through the parameter
groups in construction order: it is keyed by parameter objects, so sorting it compares tensors
elementwise and raises a size-mismatch error that reads exactly like a model shape bug.

## Checkpoints that make an extension equal to a longer run

A resumed run must be the same trajectory, so the checkpoint carries: weights, optimizer state
(moments as well as parameters), the global step, every RNG state (python, numpy, torch CPU, torch
CUDA), the batch-plan position (derived from the step counter, so the counter covers it), the
learning-rate schedule horizon, and the convergence history. Restoring weights alone restarts the
moment estimates and the schedule.

Restore RNG states onto the CPU explicitly: loading a checkpoint with a device map remaps every
tensor in it, including those byte tensors, and the setter rejects a non-CPU one.

**Resume-equivalence test.** Run N steps continuously; separately run N/2, save, then load in a
*fresh* process and run N/2 more. Require identical final parameter and optimizer digests, an
identical loss sequence on both sides of the resume point, and identical final metrics. Keep the
schedule horizon identical across segments — passing the segment length as the horizon gives the
first segment a different decay from the continuous run and fails the comparison for a reason that
has nothing to do with checkpointing.

When research mode is deterministic, the checkpoint at step k is reproducible by re-running to k.
Use that to recover a best-checkpoint measurement from a run that did not save one.

## Sweep-harness robustness

Long sweeps fail expensively, so:

- **Write results incrementally, after every cell.** An artifact written only at the end turns a
  formatting bug in the summary into the loss of every completed run.
- **Isolate per-cell failures** — catch, record the error text, continue. Report the failed cells; an
  omitted cell reads as one that was never run, which is a different claim.
- **Treat divergence as an outcome, not a crash.** Skip the update, clear gradients, record the step,
  end that run, and report it as outside the stable envelope for that rate.
- **Separate contract violations from numerical divergence by exception type.** A structurally
  invalid input must stop everything, because no learning rate fixes it; a non-finite forward over a
  valid input is divergence and belongs in the results. Conflating them either kills a sweep or hides
  a real fault.
- **Guard every path that evaluates the model**, not just the training step: a model that goes
  non-finite between steps is first observed by the periodic validation pass.
- **Check parameters for finiteness at the start of a step**, since the previous update is what made
  them non-finite and the following forward is the first sight of it.
- **Run long sweeps as one sequential chain rather than concurrently.** Two jobs wanting the same
  device produce out-of-memory failures that surface as misleading tensor-size errors, and contention
  is itself a confound in any timing or reproducibility measurement.
