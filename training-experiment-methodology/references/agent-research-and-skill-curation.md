# Agent Research, Curation & Skill-Consolidation Protocol

Use this protocol for research briefs that inform data curation, architecture comparisons, or training experiments.

## Pipeline Overview

```text
Evidence Brief  -->  Experiment Proposal  -->  Measured Receipt  -->  Canonical Skill Update & Sync
(research agent)      (design/curation)         (Colab/local run)      (anti-bloat consolidation)
```

Stop propagation at the boundary of evidence: an untested hypothesis stays in the research backlog or proposal queue and is **never** written into a canonical skill as a proven default.

## Stage 1: Evidence Brief (One Brief Per Question)

Every research lane emits concise claim records with stable IDs (`C1`, `C2`, ...):

| Field | Required Content |
| --- | --- |
| **Claim & Evidence Tier** | Label explicitly as **(1) Primary-source fact** (including clearly attributed author-reported numbers), **(2) Locally reproduced measurement**, or **(3) Untested hypothesis**. Never upgrade a cited paper result to a local reproduction. |
| **Provenance** | Exact primary URL, section/table/arXiv version, access date, dataset/model/repo commit SHA, and pinned framework version. For local measurements, attach immutable receipt paths, raw metrics, failed trials, and GPU/software environment. |
| **Experimental Setting** | Model size, token budget, hardware & wall time, tokenizer, eval protocol, baseline comparator, and exact metric delta with direction and units. Mark unavailable fields as `unknown`. |
| **SLM & Colab Tag** | Applicability: `SLM-direct` (<=8B), `scale-transfer`, or `method-only`. Runtime fit: `Colab-ready` (T4/L4/A100/H100/G4), `workstation-prep`, or `cluster-only` with rationale. Include dataset/model license and access constraints. |
| **Decision Value** | What training choice it informs, contradictory evidence, main transfer risks, and the smallest cheap discriminating check to test it locally or on Colab. |

Prefer primary papers, first-party model cards, dataset manifests, and framework source. Inspect source code for loss formulas, masking, and optimizer scaling. Record the scope and outcome of each review.

## Stage 2: Experiment Proposal

Before spending Colab CU or engineering hours, convert relevant brief claims into a 1-page proposal:
- **Citations & Hypothesis:** Cite claim IDs (`C1..Ck`), state one falsifiable hypothesis, one frozen baseline, and **one changed variable**.
- **Contract:** Target model/architecture, hardware tier, pilot-derived wall-time/CU/storage estimate, token and unique-data caps, tokenizer SHA, data manifest/split IDs, primary + retention metrics, seeds, and checkpoint/resume plan.
- **Short-Rung & Kill Criteria (frozen before launch):**
  - Exact promotion threshold from the cheap proxy rung (e.g., 50M-150M / 100M tokens) to the next rung.
  - Hard kill triggers: failing preflight (`preflight_data.py` / `preflight_step.py`), throughput/VRAM outside budget, unverified provenance or eval overlap, numerical instability, or broad-retention regression beyond predeclared tolerance.
- **Outcome Branching:** State upfront how positive, null, and negative outcomes update the skill or backlog.

## Stage 3: Update reusable guidance

Keep untested hypotheses in experiment proposals. When a measurement changes a recommendation, update the existing guidance and link to the scoped evidence. Keep project paths and private artifacts in the project record. Check skill frontmatter, relative links, and runnable fixtures before distributing an update.
