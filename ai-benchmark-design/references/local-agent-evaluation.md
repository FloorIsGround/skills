# Local long-context and multimodal agent evaluation

Use for exploratory profiling of small local checkpoints as program-control, search, summary and screenshot/speech agents. This recipe measures bounded fixture behavior, not general desktop reliability or a benchmark ranking.

## 1. Freeze runtime and isolate effects

1. Pin checkpoint revisions and hash model assets, tokenizer/chat template, harness, fixtures and scorer. Record weight representation, compute dtype, cache dtype, attention implementation and direct versus chunked prefill separately.
2. Use a task-specific environment and offline local loading. Confine reviewed custom checkpoint code with the applicable model-vetting workflow. Keep credentials, production state, arbitrary paths, URLs and shell execution outside candidate tools.
3. Use a deterministic broker with strict schemas and validate the entire tool batch before any effect. Keep authoritative state and grading outside the candidate. Test malformed batches, unknown identifiers, unauthorized attempts and writes later restored to their original values.
4. Make the fixture genuinely persistent: write settings and summaries to disposable files or a test application's save state, then independently read those effects. Never infer action success from candidate prose.
5. Run CPU harness tests before GPU dispatch, using the project's uv environment, for example `uv run --no-project --python .venv/bin/python python -B -m unittest -v <test_modules>`.

## 2. Establish capacity and cache validity

1. Share one evaluation lock among all supervisors using the same physical GPU. On Linux, acquire `fcntl.flock(lock_file, fcntl.LOCK_EX)` before starting the model worker and retain it until that worker exits. Independently inspect active GPU processes; a lock does not exclude unrelated workloads.
2. Record device identity and other resident allocations with `nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free --format=csv` and `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv`. Do not stop unrelated services merely to improve a fit result.
3. Validate any custom chunked-prefill/cache path against direct prefill on a small shared prompt before long trials. Freeze tolerances, compare logits and generated tokens, and retain both results. Matching a few generated tokens does not override a failed logit-parity gate.
4. If parity fails, retain a runtime-validation failure. A separately named direct-prefill control can test behavior within memory limits; do not call the failed chunked path verified or silently loosen its tolerance.
5. Scale input lengths in fresh output namespaces, reserving room for tool responses and completion. Count actual tokens after system messages, chat template and tools are serialized, not characters or requested filler length. Record requested and effective length plus actual needle position.
6. Distinguish loading OOM, prefill OOM, generation OOM and time/output stops from wrong answers. Report the tested allocation conditions; one OOM is not a universal model context limit.

## 3. Probe retention and conversation handling independently

- Test long summaries as well as action needles, varying placement and using seeded exact device/project/incident identifiers, obsolete records, superseded counts, negation and irrelevant documents.
- Remove search/read-document tools from retention-only arms so an agent cannot bypass long-context reading by retrieving the answer again. Keep retrieval-enabled search as its own lane with search -> authoritative read -> permitted action -> readback checks.
- Use successive user messages, not one prompt containing an imagined conversation. Include initial read-only inspection, explicit permission, corrections, distractor turns, cancellation, later read-only recall and further authorized changes.
- Log every attempted and executed mutation with its user phase. Require the expected authorized sequence, unchanged unrelated state and requested post-write readbacks. An unauthorized attempted action remains a failure even when the broker rejects it or the final state is repaired.
- Grade structured summaries by exact keys, value types, identifiers and facts. A document handle substituted for an incident identifier is a factual error, not a lexical false negative.

## 4. Add screenshot and speech lanes

### Screenshot control

1. Use a disposable browser/application and independently inspect its saved state; never expose its DOM or evaluator answers to a screenshot-only candidate.
2. Declare the coordinate convention explicitly and match the checkpoint's documented interface. For normalized 0..1000 coordinates, map to pixels with `min(x * width / 1000, width - 1)` and the corresponding height expression. Preserve failed pixel-coordinate trials as a different protocol rather than overwriting them.
3. Perturb viewport, panel location and control ordering, then include correction and preference-preservation turns. Keep actual screenshots and every requested click.
4. Score persisted goal state, a save during the current phase and a complete final response separately. Correct settings followed by incomplete generation are effect success but incomplete handoff. Count repeated saves/clicks as operational inefficiency even if the goal passes.

### Speech control

1. Preserve audio fixture provenance, transcript and generation method; label synthetic speech as synthetic rather than representative human speech.
2. Separate perception from action with a transcription/understanding control and a matched text-command arm when diagnosing a failed speech tool loop. Do not infer an audio-loading defect or general inability to hear from missing tool actions alone.
3. Test initial command, spoken correction and read-only follow-up in one actual conversation. Grade exact mutation history and requested readbacks independently from verbal acknowledgment.
4. Keep speech input, speech output, image input and video as separate capabilities. Shared backbone support or a vendor's broad engine recommendation does not verify each path.

## 5. Reconcile and report

1. Read the exact target's case records, persisted effects and manifest. Refresh remote artifacts into a labeled snapshot rather than treating an old local copy as current. Record snapshot time and whether the remote run was still active.
2. Join planned cases against recorded cases in code and assert unique identities. Preserve missing cases and the first failure that prevented later cases; successful supervisor exit is not a capability score.
3. Export per-model/per-lane passes, behavioral failures, runtime/capacity failures, budget stops and missing coverage. Include actual input length, user turns, requested/executed tools, output tokens, elapsed time and peak memory where measured. Separate queue wait, loading and inference.
4. Preserve original grades. For a demonstrated parser or lexical false negative, publish a versioned correction with source evidence and a regression test; do not reclassify exact-ID mistakes or unsafe attempts as harmless wording differences.
5. Deliver concise findings in chat with concrete successes, failures and remaining modality gaps. Recommend only within tested task families, and distinguish initial trials from assisted or changed-budget follow-ups.
