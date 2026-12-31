# Worked Example: Nation-Sim Agentic-World Design Package Review

Review of `docs/agentic_world/` (10 markdown + 4 JSON schemas + 4 examples) in a
nation-simulation repo, against the live `src/nation_sim/` code and the
`/tmp/AI_Diplomacy` checkout. Result: no blockers, 1 high, 6 medium, several
low. Each checklist item below shows the concrete catch.

## Checklist item → concrete catch

**1. Verify claims about the live repo (all checked, all true here):**
- "world generation is a pure function of seed and dimensions" → `world.py`
  `generate_world(seed, region_count, country_count)` ✓
- "keyed randomness" → `rng.py` `(seed, tick, system_id, entity_id, draw_index)` ✓
- "phase 0 reserved for queued commands" → `PHASE_GRAPH.md` step 0 (doc-only;
  `simulation.py advance()` has no command phase — acceptable, package says
  "scaffold, not implemented")
- "only NumPy runtime dep" → `pyproject.toml` ✓
- README's listed foundation fields → grep `state.py` CountryStore/RegionStore ✓

**2. Invented current functionality about the external checkout (the HIGH):**
- Doc: "`ai_diplomacy/agent.py` stores objectives, relationships, relationships
  history, private messages, declarations, strategic plans and diaries on each
  agent." → grep showed actual fields: `goals`, `relationships`,
  `private_journal`, `full_private_diary`, `private_diary`. No objectives /
  history / messages / declarations / plans.
- Doc: "`game_history.py` writes … board state and token/cost summaries." →
  `Phase` dataclass holds plans/messages/orders/results/summaries only; board
  state is in `lmvsgame.json`; token/cost comments in `clients.py` literally say
  "can be added later"; only word-count token *estimates* exist in analysis.
- RESEARCH_SYNTHESIS "The local checkout confirms these are separate code paths"
  was therefore over-broad for token/cost summaries.
- Also verified positives: `--seed_base` reproducible batches and
  `--resume_from_phase` continuation both real; `git remote -v` matches the
  cited `GoodStartLabs/AI_Diplomacy` URL.

**3. Mechanical schema validation:** all 4 examples validated with
`Draft202012Validator`; recursive `$ref` walk OK. State VALID explicitly — it
proves the mismatch problem is semantic, not syntactic.

**4. Scale-consistency (medium):** example "treasury forecast" 120–240M vs
actual 12-region country treasury ≈ 6e12–1.5e14 micro (MONEY_SCALE=1e6);
"infrastructure grant" 50e6 micro ≈ 50 whole units vs ~2.6e11 micro/day
maintenance per 100k-pop region. Off by 4–5 orders of magnitude. Payload unit
`amount_minor` never defined (schema `payload` is untyped object).

**5. Invariant conflict (medium):** scenario `generator_parameters
.initial_treasury_multiplier_ppm: 700000` — applying 0.7× to country treasury
alone breaks `WorldState.validate()` (`state.py`: treasury must equal Σ owned
region budgets). Only scaling region budgets keeps validation green; package
never says so, and `generate_world` accepts no such parameter.

**6. Schema/prose mismatch (medium):** `AI_DIPLOMACY_ADAPTATION.md` §8 documents
ledger records "message/proposal sent/received", "command accepted/rejected/
applied", "commitment transition" — but `trajectory-record.schema.json`
`record_type` enum has only `message_sent`, `proposal_transition`,
`command_submitted/rejected/applied`. No received, no accepted, no commitment
transition. Proposals prose requires start/end, conditions, signatures; schema
has only `expires_tick` + `terms`.

**7. Deterministic replay (medium):** schema permits arbitrary future
`effective_tick` while `SYSTEM_ARCHITECTURE.md` limits first-slice checkpoints
to "no queued command pending" and defers queue-in-snapshot "later" — a pending
queue survives the checkpoint as soon as any command is dated past the next
epoch. Also: cadence prose (weekly review + monthly decisions + seasonal
contracts) not expressible in `scenario.schema.json` (single
`regular_interval_days`); scenario hash absent from trajectory records.

**8. Citations:** verified arxiv IDs via
`https://export.arxiv.org/api/query?id_list=...` — all real, including the
unusual 2026 ID (2603.00113).

## Post-review closure

The package was corrected after the review rather than treating findings as a
read-only report:

- replaced invented `AI_Diplomacy` field/file-responsibility claims with the
  exact agent and phase-history ownership found in code;
- changed the fiscal initializer from a derived treasury multiplier to an owned
  regional-budget multiplier, followed by aggregate recomputation, validation,
  and scenario/checkpoint hash binding;
- rescaled forecast/grant fixtures to the simulator's micro-currency magnitude;
- added scenario hashes and the missing message/proposal/command/commitment
  trajectory events;
- constrained v1 `effective_tick` to the immediately following phase 0 so a
  non-persisted command queue cannot cross checkpoints;
- added proposal lifecycle fields and clarified single decision cadence versus
  non-model report/system cadences;
- reran all Draft 2020-12 validations, citations, relative links, regression
  string probes, lint, dual-runtime tests, and git diff checks.

Operational lesson: this review finished asynchronously after an initial
"complete" commit. A follow-up hardening commit repaired the artifact, but the
better class-level workflow is to treat the review as a publication gate and
wait for its completed status before the first final/commit claim.

## Deliverable lessons

- Lead with verdict ("no blockers; one high…"), then ranked findings, then a
  verified-correct list.
- Every finding: exact file path + section/line + concrete patch (rewrite for
  prose; enum/field additions for schemas).
- Positive verifications are findings too — they show claims were actually
  checked rather than assumed.
