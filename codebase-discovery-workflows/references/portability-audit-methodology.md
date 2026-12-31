# Cross-Codebase Portability Audit — Methodology

Companion to Phase 8 of `codebase-discovery-workflows`. Use when asked to audit
a source system and decide what to port/adapt into a target system (e.g. an
experimental reference repo → a new deterministic engine). Read-only: never edit
either tree.

## 1. Two-tree inventory (parallel)

- `search_files(target="files")` on BOTH trees in the same turn; exclude
  vendored noise (`__pycache__`, `.venv*`, `node_modules`) via path/glob.
- Read both READMEs + design docs FIRST. Capture the *claimed* architecture
  (modules, data flow, feature list) before reading any implementation.

## 2. Claim-vs-implementation verification

Treat every README/design bullet as a claim. Verify with greps:

| Claim signal | Check for |
|---|---|
| Feature described in README | Is the module imported/called in the orchestration loop? |
| "Memory system", "consolidation" | Trigger condition in the main loop; is it gated on a flag? |
| Disabled/deprecated paths | `if False:`, `if 0:`, commented-out calls, `# disabled for now` |
| Ablation leftovers | Hardcoded `include_X = False` with "REVERT THIS" comments |
| "Future explorations" sections | Explicitly NOT implemented — do not credit |
| Dead modules | Present in tree but never imported anywhere |

Tools: `grep -n "def \|import \|if False\|REVERT" <main_loop>.py`,
`search_files` for imports of each module name.

## 3. Trace the orchestration loop

The main entry (game/sim loop) tells you the REAL wiring order and which
modules are merely present. Record: which phases/decisions happen, at what
cadence, which are parallel, which are gated off. This is ground truth for the
matrix.

## 4. Verdict matrix template

One row per mechanism. Every row needs file:line evidence from the source tree.

| System | Evidence | Verdict | Why |
|---|---|---|---|
| e.g. offline analysis pipeline | `analysis/readme.md:7-12` | ADOPT | schema-agnostic, deterministic |
| e.g. relationship updater | `agent.py:466-695` | ADAPT | keep 5-level ordinal store; drop LLM-narrative updater for event-driven recalibration |
| e.g. planning phase | `planning.py:11-89` | DEFER | target has no strategic goals yet (growth-step dependency) |
| e.g. diary-as-intent detection | `analyze_game_moments.py:639-663` | REJECT | circular self-report (see confounds) |

Verdict rules:
- **ADOPT** — deterministic, portable as-is: protocols, message formats,
  analysis pipelines, batch harnesses, scoring heuristics, snapshot/resume
  mechanics.
- **ADAPT** — the *concept* transfers but the mechanism must change: swap
  LLM-narrative state updates for event-driven logic, move agent state from
  hot path to out-of-band, replace brittle parsing with structured output,
  replace `.format()` JSON-brace escaping with a real templating/validation.
- **DEFER** — depends on target capabilities that don't exist yet (check the
  target's own growth/roadmap docs).
- **REJECT** — violates target invariants (determinism, storage model,
  parallelism-ownership, scale), circular, unverifiable, or dead code.

## 5. Contract extraction (authoritative vs cold)

For each adopted/adapted system, name the data the TARGET must add:

- **Authoritative** (goes into schema/hash/snapshot; must be deterministic):
  numeric matrices (e.g. `int8 (C,C)` relationship matrix), structural stores
  (treaties — created only at structural barriers), keyed-RNG draw ids.
- **Cold / out-of-band** (never in the hash): message logs, plans/directives,
  diaries/context, decision/command records. These feed the offline analysis
  pipeline.

Also specify cadence: daily vs multi-day period vs event/command-driven, and
where it sits in the target's phase graph. If the target has explicit rules
(e.g. "one parallelism owner per phase", "LLM layer consumes snapshots and
issues commands, never owns state"), state how the port conforms.

### 5a. Action survivability and conservation audit

Before calling a proposed command feasible, trace every field it touches across
a complete authoritative cycle:

```text
command validation
    -> write target
    -> same-tick phase transforms
    -> scheduled/automatic policy update
    -> aggregation or derivation
    -> snapshot + canonical hash
    -> next decision observation
```

For each action, answer:

1. Is the target independently authoritative, or recomputed from other fields?
2. Will an existing daily/periodic rule overwrite the command before its effect
   can be observed?
3. What conservation invariant applies (money, inventory, population, capacity)?
4. If the effect is delayed, where is the project/queue state stored and hashed?
5. Does snapshot replay restore pending actions and policy targets exactly?
6. Does the observation expose the intended result without leaking hidden truth?

Common failure patterns:

- **Derived-balance mutation:** a supposed central treasury is actually the sum
  of regional balances. A direct central-to-region transfer either disappears
  on aggregation or double-counts money. Use an explicitly independent reserve
  or make redistribution zero-sum across source balances.
- **One-tick policy write:** the command sets a tax/rate field that an automatic
  policy phase changes every tick. Add a persistent target plus a bounded
  convergence rule, or explicitly replace the automatic rule for that actor.
- **Unfunded state improvement:** infrastructure/readiness increases without
  debiting a balance or creating a delayed project. Define cost, schedule,
  cancellation, and completion state before exposing the action.
- **Schema-valid but semantically illegal:** JSON Schema proves shape only.
  A compiler/runtime validator must enforce identity uniqueness, authority,
  bounds, timing, resource sufficiency, conflict resolution, and observation
  freshness.

This audit is mandatory for simulation ports because plausible action names can
hide impossible target semantics. It also improves non-simulation portability
work whenever the target has caches, denormalized fields, materialized views,
background reconcilers, or state machines that can overwrite direct writes.

## 6. LLM-agent confound checklist

When the source system uses LLMs as agents or judges, name the confound
explicitly instead of saying "unreliable":

1. **Self-reported ground truth (diary-as-intent).** Intent/deception
   classification reads the agent's OWN LLM-written diary (often keyword
   matching: "mislead", "while actually", "stab"). The diary is role-played
   prose, not evidence of planned deception — circular.
2. **Judge reads what it can't verify.** A different LLM "judge" is fed the
   same prompts/diaries; its output is then reported as metrics (lies,
   betrayals, strategic moments). It measures text patterns, not outcomes.
3. **Parse-success as capability.** Telemetry CSVs log "success" = JSON parse
   succeeded, which confounds model capability with prompt-template
   brittleness. Prefer deterministic success flags from the engine's command
   log.
4. **Feedback loop.** If the agent's diary is fed back into later prompts, the
   measured quantity ("intent") influences the very orders it is compared
   against — not independent.
5. **Determinism conflict.** LLM calls make runs unrepeatable; incompatible
   with seed/hash-equality contracts. The LLM layer must be external,
   snapshot-in / command-out.
6. **Scale mismatch.** Per-entity Python agent objects + per-phase LLM calls
   don't port to dense-array, high-entity-count targets. Use coarser actors or
   opt-in out-of-band agents.
7. **Parsing sprawl as symptom.** Hundreds of lines of regex/json5/json-repair
   fallbacks signal missing structured-output enforcement — recommend
   tool-use/JSON-schema instead of porting the fallback chain.

## 7. Minimal vertical slice

Close the audit with the smallest deterministic end-to-end system that proves
the adopted contracts + protocol WITHOUT the rejected machinery. Template:

1. Add the authoritative store (numeric matrix) + cold logs to the target schema.
2. Add a slow-cadence deterministic policy phase driven by current aggregates
   (no LLM) using keyed RNG — stays hash-identical.
3. Port the message/negotiation PROTOCOL (rounds, private/global, repetition
   guard) deterministically.
4. Wire the offline analysis pipeline to the target's logs (adapt the source
   repo's p1/p2/p3 CSV pipeline + scoring).
5. Optional: external LLM adapter (snapshot-in, command-out) for future
   experiments — out-of-band by construction.

Rationale to include: "prove the data contract first; add the clever layer
later, out-of-band."

---

## Condensed worked example: AI_Diplomacy → nation simulation (2026-08)

Source: `/tmp/AI_Diplomacy` (GoodStartLabs clone) — 7-power Diplomacy with
per-power LLM agents (~9 LLM calls/phase), diaries, negotiations, planning,
experiment runner, offline analysis pipeline.
Target: `<sim-repo>` — dense NumPy SoA,
deterministic keyed RNG, hash-equal single/parallel runs, one parallelism owner
per phase, LLM layer must be external snapshot-in/command-out
(`ARCHITECTURE.md:15`). Target has NO diplomacy code yet
(`DATA_SCHEMA.md:48` defers relationships; growth step 5 = diplomacy).

Highlights (full file:line evidence in the session report):
- **ADOPT**: offline analysis pipeline (`analysis/readme.md:7-12`,
  `analysis/statistical_game_analysis.py:66-101`), seeded batch experiment
  runner + plugin analysis contract (`experiment_runner.py:448-464, 519-520`),
  outcome scoring (`summary.py:24-118`), snapshot-resume "critical state"
  harness (it's just copy-snapshot + resume: `lm_game.py:260-280`,
  `critical_state.py:27-60`), responsiveness/ignored-message metric
  (`game_history.py:458-525`).
- **ADAPT**: 5-level ordinal relationship store (`agent.py:27` → int8 pair
  matrix), negotiation protocol + repetition guard (`negotiations.py:146-161`),
  BFS possible-action context (`possible_order_context.py:18-114` — the only
  fully deterministic AI_Diplomacy component), dual-layer diary + year-based
  consolidation (`diary_logic.py:14-151` → cold store), client abstraction +
  retry/logging (`clients.py:43-150+`), validation-envelope state updates
  (`agent.py:948-1170`).
- **DEFER**: planning directives (`planning.py:11-89`), betrayal/moment
  analysis (`analyze_game_moments.py:258-401`), order generation — all need the
  target's economy/military slices first.
- **REJECT**: diary-as-intent classification (`analyze_game_moments.py:639-663`
  — keyword match on the agent's own prose), LLM-judge metrics (judge =
  gemini-2.5-flash default, `:65`), `.format()` JSON-brace escaping hacks
  (`agent.py:721-733`), ~220-line JSON repair fallback chain (`agent.py:107-325`),
  per-entity agent objects in-sim, async LLM calls inside the phase
  (`lm_game.py:356-407`), disabled order-diary dead path (`lm_game.py:434`).

Lesson encoded: the source's strongest assets were its deterministic
protocols and offline analysis; its weakest were the LLM-judge/self-report
machinery — exactly the pattern this methodology is built to surface.
