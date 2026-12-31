# T3 transport and evidence recovery

Use native MCP tools first. Load this only for an actual transport failure, uncertain response, fallback need or truncated result. It does not override task authority or native permission denials.

## Reviewed local helper

`scripts/t3_mcp.py` is a loopback-only OAuth transport. It checks stored issuer binding and expiry, validates live schemas and retains a sanitized operation ledger. It never refreshes/rebinds credentials or automatically retries operations. Expired or missing tokens require the supported native refresh/login flow. Do not print tokens or use the helper after a denied native call to bypass that decision.

Use the installed skill's absolute script path and existing project environment. Inspect its current help before forming a call. A Hermes example for an available environment is:

```text
uv run --no-project --with 'mcp<2' --with pyyaml --with jsonschema <skill-dir>/scripts/t3_mcp.py call orchestrator_capabilities '{}'
```

Dependency acquisition still needs the task's existing installation authority; prefer dependencies already available. The helper's `--allow-write` flag acknowledges a task-authorized write-capable method, not a server-permission override. Thread reads have that annotation because they can acknowledge delegated delivery. Strict read-only audits should use saved/pure transcript access rather than defeat the annotation.

For a workflow that actually needs the helper's `watch`, inspect supported bounds and preserve the exact thread/run. Keep each wait below the outer timeout. Exit 0 establishes only that pinned run's completion; exit 2 means failure or bounded exhaustion; exit 3 means interrupted monitoring with status unverified. On exit 2, inspect the saved `wait.timedOut`, exact run status and pending requests before diagnosing a provider failure. If the same authorized run is still active and has no automatic parent-wakeup contract, re-arm a finite monitor for that run, saving a new output file and monitor handle; do not relaunch the work or overwrite the first watch's evidence. Surface a genuine user-only approval separately from an ordinary timeout. OAuth recovery resumes the same run. These examples do not justify adding a watcher to a delegate whose `next` already delivers completion.

## Unknown dispatch and schema failures

Reconcile a lost response against the stable request ID, local operation ledger and actual task state before retrying. Preserve the same key for recovery; use new keys for genuinely new operations. Distinguish rejected-before-execution calls from admitted/unknown effects. Preserve IDs byte-for-byte, including percent escapes.

A deferred local MCP adapter may accept one invocation per payload. Use the exposed batching API correctly; do not infer that a rejected batch executed, or that an execution helper exposes another tool namespace.

Answer app-owned pending questions using the live schema. Where `respond.answers` is a question-ID-to-string map, a provider-native nested answer object is not interchangeable. Read back the request and successor state rather than launching another thread to apply the answer. Approval and secret-entry requests retain their separate user-only handling.

## Complete evidence before interpreting it

Recover both timeline pages and truncated item continuations. Read a locally spilled `full_output_path` when supplied rather than parsing its head/tail display. A line-numbered display can still truncate a long JSON line. Print allowlisted summaries instead of dumping nested arrays.

If one JSON document is followed by known transport framing, use `json.JSONDecoder().raw_decode` on leading-whitespace-trimmed text and inspect the trailing bytes. Accept only whitespace or recognized completion/CWD markers; unexpected trailing data remains unresolved. If the command intentionally emits multiple JSON documents, decode and validate the declared sequence and count, including its terminal status, before accepting a recognized trailer. Do not weaken parsing or rerun successful external operations to repair a display truncation.

Preserve raw worker evidence and record a mistaken parent probe as a verification limitation. Correct its binding or comparison contract without altering production expectations merely to get a pass. Attribute the recovered evidence at its actual level: saved execution, static analysis, fixture or fresh live operation.
