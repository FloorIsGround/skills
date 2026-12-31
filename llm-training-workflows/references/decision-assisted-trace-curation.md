# Decision-assisted session trace curation

## When to use

Use when turning private assistant/tool sessions into post-training data with local privacy filtering, dependency-aware pruning, concise reasoning supervision or preference pairs. Treat this as an experimental design, not a validated curator or an authorization to scan/export private data.

## Local archive review procedure

1. Resolve the active profile and open its session store with a SQLite URI using `mode=ro`,
   `PRAGMA query_only=ON` and an explicit read transaction. Inventory metadata first; do not print
   message text, source IDs, tool arguments or reasoning into reports. Test profile isolation and
   source non-mutation against a disposable database before touching the real archive.
2. Apply snapshot/canonical-history gates before splitting episodes. Inspect active, inactive,
   compacted, summary and rewind flags; exclude open/recent sessions under a declared age policy.
   Group explicit session lineage and available project metadata, but label unknown-project splits
   provisional instead of treating them as valid independent holdouts.
3. Preserve complete tool groups at user-turn boundaries. Require unique call IDs, matching results,
   exact JSON argument shapes and a complete terminal assistant message. Reject multimodal content
   or oversized episodes for separate review rather than silently discarding or truncating them.
   Retain prior/parent context for training; a bounded review payload that omits it is not a valid
   student prefix.
4. Quarantine suspected secrets before writing review content. Pseudonymize strings recursively
   without changing JSON value types; use keyed, category-separated identifiers consistently across
   calls/results and turns. Keep keys and source-row receipts owner-only and separate from the
   review payload. Use exclusive output creation, directory mode `0700` and file mode `0600`.
5. Run an independent local scan on the transformed artifact. A tested option is an isolated
   `uv run --no-project --with detect-secrets==1.5.0` Python runner using
   `SecretsCollection.scan_file` and `transient_settings`: retain the selected plugins, set
   `filters_used=[]` so embedded allowlist comments cannot bypass checks, and deny socket connection
   and DNS resolution while scanning. Report detector categories/counts, never secret match values.
   Attribute only matches equal to exact generated pseudonyms as known scaffolding; do not blanket
   allowlist high-entropy strings or call zero unexplained matches a privacy guarantee.
6. Stage a bounded local review queue with explicit provenance, limitations, `training_approved=false`
   and all imitation labels disabled. Report overlapping quarantine reasons separately from disjoint
   population totals. Distinguish structurally eligible, detector-unflagged, staged and approved
   episodes; missing schemas or unverified historical success remain admission blockers.
7. Admit only independently reviewed episodes with sufficient context, tool contracts and validated
   targets. Preserve an exact versioned source/script fingerprint and transformation receipt; a
   keyed digest identifies provenance but is not a frozen backup of the source. Do not send queue
   contents to a remote model or another host merely because deterministic scans passed.

## Separate decisions and evidence

- Separate span/entity detection, policy-conditioned privacy action, discourse usefulness, causal tool necessity and externally verified task success. A generic PII classifier or typed decision checkpoint is not proven on all these contracts.
- Use deterministic secret-format and known-identifier checks plus local contextual span detection. Let a typed decision model recommend keep/mask/pseudonymize/exclude/review under an explicit destination policy. Low confidence means quarantine/review, not permission to transmit. Evaluate secret recall and benign over-redaction separately; no detector establishes zero leakage.
- Keep stable local pseudonyms for entities whose cross-turn identity matters. Preserve types and JSON structure and inspect indirect identifiers in paths, URLs, filenames, tool arguments/results and metadata. Pseudonymization preserves linkability and does not establish anonymity. Remove/review examples if safe transformation destroys their task semantics. Keep any reidentification mapping separate and access-controlled; do not publish unsalted hashes of low-entropy identifiers as anonymous IDs.
- Never expose raw source snippets in new logs/reports. Run independent post-transformation checks before an explicitly approved teacher upload. Local filtering does not itself grant cloud-export permission.

## Pruning must preserve causal validity

- Keep immutable source histories and write versioned derived copies with source-turn IDs, edit policy, proposed/accepted actions, label origin and validation status. Raw receipts and mappings can themselves be sensitive; minimize and protect them.
- First remove obvious narration or duplicate static content as proposals. A repeated read may detect changed state or verify a write; a failed call may reveal information needed for recovery. Absence of downstream quotation is not proof of irrelevance.
- Preserve matched tool-call/result structure, parallel-call IDs, argument provenance, authorizations, corrections, state-changing operations and verification evidence. Deleting a call while retaining facts first learned from its result teaches unsupported knowledge. Deleting a side-effecting call while retaining its final state invents an impossible trajectory.
- Validate edited traces structurally and with dependency checks. Replay branches in a disposable fixture/simulator where possible; do not replay old production commands. A stored successful outcome is observational evidence, not proof that the pruned branch would succeed. Reject or defer unverifiable causal edits.
- Loss-mask an undesirable historical assistant turn while retaining necessary context when deletion would falsify the record. Loss masking avoids imitation but does not shorten the input history.
- Offline curators may inspect the full trace to discover dependencies. Student decisions and teacher-generated rationales must still receive only the history available before that decision. Changed actions require replayed outcomes, not automatic reuse of archived results.

## Efficiency training

- For reasoning-token efficiency experiments, track reasoning separately from answer length. Preserve useful explanation, code, evidence and requested detail in final responses. Measure reasoning, final-answer and tool-argument tokens separately across the whole task; reject apparent reasoning savings caused by moving deliberation into visible answers, extra calls or retries. Keep style objectives separate from length pressure. Prefer matched candidates that hold valid actions and final-answer content fixed while varying reasoning, then validate student task performance; avoid teaching removal of necessary uncertainty or checks.
- Separate input-context compression from reducing student-generated reasoning and tool actions. A shorter archive alone does not demonstrate a more efficient policy.
- Produce conservative and more aggressively concise candidate trajectories. Use a decision model to propose edits/rank review priorities, a generative teacher to rewrite when needed, and independent checks to admit targets.
- Prefer verified concise SFT first. For preference training, compare continuations under the same prefix/task and prefer shorter ones only when they meet the same correctness, evidence, safety and recovery requirements. Do not train a preference for premature success claims.
- Learned efficiency/necessity scores are not sufficient RL rewards; policies can exploit the curator. Keep hidden external success checks and compare untouched model, rules-only curation and rules-plus-model curation.
- Keep genuine long-dependency examples and difficult recoveries in the mixture. Maximal pruning can destroy the very supervision needed for long-context coherence. Test the student's ability to use compressed demonstrations; a large teacher's sufficiency judgment may not transfer to a small student.

## Conditional verbosity for multi-turn reasoning agents

- Treat the target as general multi-turn tool-using behavior, not isolated function-call formatting. Preserve user interruptions/corrections, dependent actions, failure recovery, authorization, long-range constraints and evidence-backed completion. Hold out tool/task families, not only surface phrasings.
- Train answer verbosity independently of reasoning economy: concise deliberation can precede a detailed final explanation. Use ordinary clearly scoped instructions for brief/normal/detailed answers before considering new control tokens. These are proposed training conditions, not an existing Granite API parameter. Start with a prompt-only baseline.
- Derive matched answer variants from the same verified trajectory, preserving facts, actions, outcomes and mandatory caveats while changing useful explanatory depth. Give each variant its corresponding verbosity instruction and keep all siblings in one session/project split. Include efficient reasoning with detailed answers and harder reasoning with brief answers to reduce control entanglement.
- Preserve normal user overrides such as 'show the details' and later 'just the result'; scope verbosity to user-facing communication, distinguishing progress updates from the final answer. Do not satisfy detailed mode with repeated padding or expose the reasoning trace as the final answer.
- Score instruction-conditioned completeness/usefulness, unnecessary detail and required-evidence retention alongside actual token counts. More words alone do not establish detailed-mode quality, and terseness is not a universal preference label. Keep reasoning-token reduction separate and guard against moving deliberation into prose or tool arguments.

## Pilot acceptance

Hand-review a stratified sample with secrets, benign lookalikes, redundant narration, necessary repeated reads, failed-call recoveries and early constraints referenced much later. Split by source session/project with all rewrites and siblings together. Audit residual disclosure, incorrect deletion, protocol/dependency validity, automatic coverage and review rate separately. Measure actual Granite task success, total reasoning/output tokens, tool actions, latency and long-context regressions on held-out tasks. Report proposed versus accepted edits and raw versus guard-corrected curator performance; treat model suggestions as weak labels until independently verified.
