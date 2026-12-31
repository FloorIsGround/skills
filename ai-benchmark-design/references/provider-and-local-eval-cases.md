# Domain-Specific Evaluation Cases (Providers, Local Agents, Sparse Coding & Compression)

Domain-specific examples for applying the benchmark design skill.

## 1. Coding-Provider & Openweight Agent Comparisons
- **Genuine multi-turn agent episodes:** Requests resembling recent projects require real multi-turn tool-enabled episodes (repo exploration, edits/research, command/test feedback, revisions) sandboxed at the OS/broker boundary. Output-only pure-function pilots establish connectivity/codegen baselines only — label missing tool phases as incomplete.
- **Effort & route controls:** Prefer high/max documented reasoning effort for primary openweight quality arms; do not carry low smoke-test effort silently into measured runs. Verify outgoing wire fields (`reasoning_effort`, `reasoning.enabled`) and actual visible/usage reasoning counters independently — some OpenRouter endpoints return nonempty `reasoning.text` while reporting `reasoning_tokens: 0` (report visible characters and mark true reasoning tokens unknown).
- **Billing & privacy boundaries:** Keep free-model identity, account routing, and spend permission distinct; using an existing subscription never authorizes replacing a requested free model with a metered one. Check `free_model_daily_requests` explicitly. Sanitize sampled recent sessions into task specs; never transmit raw private histories.
- **Efficiency & tool accounting:** Compute efficiency as **all consumed tokens** (including failed attempts and retries) divided by fully passed tasks (never count connectivity smokes as passed coding tasks). Count individual tool invocations (requested vs. completed/failed, broken down by exploration/edits/commands/research) across both full attempted sets and the selected both-pass diagnostic subset. Verify `references/coding-provider-evaluations.md`.

## 2. Weakness Discovery for Post-Training Data
When profiling candidate models (e.g., Beam, DeepSeek, or SLM bases) to target post-training data:
- Preserve reproducible initial states, provenance/licenses, observable action/tool trajectories, independent checks, failure tags, and verified corrected alternatives.
- Separate capability failures from adapter/infra errors and budget truncations before prioritizing data. Never promote raw failed traces as SFT targets or assume a passing final artifact implies every intermediate action was good. Curate demonstrations, same-context preference pairs, and replayable verifier tasks as distinct products while retaining capability-regression suites. Confirm weight/license/data-use terms before promising fine-tuning of a hosted model.

## 3. Local Long-Context & Multimodal Agent Profiling
Consult `references/local-agent-evaluation.md`:
- Separate short prompts, genuine multi-turn user follow-ups, long-context actions/summaries, document search, and supported modalities. Restrict retrieval tools during retention-only tests so the model cannot re-read the hidden answer.
- Grade attempted authorized actions, persisted state effects, requested readbacks, and clean completion separately.
- Serialize capacity trials per physical GPU with a shared lock (allowing distinct GPUs to run independently) while recording other resident allocations rather than killing unrelated services. Isolate capacity-prone cases in fresh workers so an OOM cannot silently drop subsequent tasks; expose planned vs. recorded case counts.
- **Local TTFT:** Measure at the first generated-token callback with CUDA sync (skip prompt callback), verify streamed counts against returned IDs, separate prefill from decode, and note that first special/reasoning token != first visible answer and text-only timing != multimodal timing.
- **Concurrent latency:** Always pair loaded percentiles with a `--concurrency 1` serial anchor to separate inference speed from queue depth.

## 4. Sparse Reconciled Multi-Label Human Coding
- Score blank cells as reviewed negatives **only** on explicitly allowlisted sheets where the researcher attested that policy, guarded by requiring >=1 parseable in-codebook positive on that sheet.
- Keep rows with retired-only labels in active-arm negative denominators; never score uncoded future cohorts as all-negative.
- Verify exact `(source row, active label)` prediction sets against a completed checkpoint fingerprint binding model, prompts, index, inputs, and params. Count invalid predictions as abstentions (including positive abstentions in recall/F1). Report per-sheet/per-label support, micro/macro metrics, coverage, and an all-no baseline; treat cross-cohort pooling as descriptive until participant/session identity is resolved. Build meeting-facing reports strictly from aggregate allowlisted fields (verify zero raw transcript text appears).

## 5. Tiny-SLM Tool Calling & Context-Compression Pilots
- **Tiny-SLM tool & extraction sweeps:** Sweep zero/short/long prompt variants with the pinned native template (more few-shot examples can sharply degrade sub-2B models), and grade exact span extraction, multi-item completeness, and abstention even when output JSON/grammar is valid. Report raw vs. grammar/retrieval-guarded selection and suppression separately, calibrate on held-out target data, and recheck whether model confidence scores remain populated after fine-tuning.
- **Context-compression pilots & historical run recovery (`references/compression-pilot.md`):** Report original session size, actual summarizer prompt size, retained-tail size, and final context size separately. Score required headings/exact identifiers independently from semantic fidelity (attribution errors, omitted constraints, stale state). Describe a pilot without a completed baseline as feasibility evidence, not comparative superiority.
- When recovering earlier experiment status: inspect continuation sessions and raw manifests directly (do not trust generated model summaries as proof actions ran), compare planned vs. recorded arms, keep missing usage/cost labeled `unknown`, separate price estimates from billed cost, and do not infer non-truncation without `finish_reason`.
