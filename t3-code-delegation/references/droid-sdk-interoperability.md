# Droid SDK and OpenCode Go interoperability

## Boundaries

- Discover T3's live driver catalog before claiming a Droid integration exists. Installing an SDK does not register a T3 provider. If absent, a native provider needs model discovery, create/resume, streaming, cancellation, permission/question handling and app-owned orchestration tools.
- Separate SDK import, CLI catalog discovery, authenticated generation, and T3 integration evidence. Catalog discovery does not establish account entitlement, provider authentication or tool-call compatibility.
- Use official Factory SDK/BYOK and OpenCode Go/harness documentation at execution time. Package behavior differs across language versions.

## Local compatibility evidence

At a probe with Droid CLI 0.211.0, Node SDK `@factory/droid-sdk@0.10.0` standard `listModels()` required a Factory API key before spawning. Its helper resolved only an explicit `apiKey` or `FACTORY_API_KEY`. Do not invent a dummy key or extract unrelated credentials to bypass that condition. Python `droid-sdk==0.5.0` successfully requested 48 catalog entries through the local CLI without an explicit key. This was metadata-only, not generation or proof of a working Factory account. Recheck on upgrade. Prefer Node 20+; the Node package's nominal >=18 support requires global Web Crypto unavailable by default in Node 18.

## Native ACP and community wrappers

Check the native ACP route before adopting an unofficial SDK. Factory's official IDE guide documents `droid exec --output-format acp`, supporting browser login or a legitimate Factory API key. This can avoid the Node high-level SDK's separate key preflight, but does not establish unauthenticated inference or a ready-made T3 provider. Source: https://docs.factory.com/ide-integrations .

Community candidates are source-reviewed, not runtime-validated:
- https://github.com/pivanov/agents-wire : a unified TypeScript client for Droid and OpenCode, with Droid launched through native ACP. Supporting both agents is not the same as routing OpenCode Go into Droid. Its Droid install/auth guidance is not an authoritative replacement for Factory documentation.
- https://github.com/monkey-w1n5t0n/droid-sdk (`@activade/droid-sdk`): Bun-oriented CLI wrapper with string model selection, streaming and resumed sessions. Inspected spawn code delegates to CLI without its own mandatory API-key preflight. Underlying CLI/provider authentication still applies.
- https://github.com/notdp/droid-agent-sdk : pure-Python JSON-RPC wrapper, but inspected startup code hardcodes a Droid path and `/tmp` FIFO/log locations and includes older CLI flags. Adapt lifecycle/temp-path assumptions before use.
- https://github.com/codyde/droid-sdk : TypeScript bot/session wrapper explicitly documenting a required Factory API key; not a demonstrated solution to that requirement.
- https://github.com/saboya/opencode-factory-droid is the opposite direction: Factory inference inside OpenCode's own agent loop, not Droid's harness funded by Go. Do not equate the two or adopt client-identity emulation without review.

Prefer official Python SDK or native ACP for a new provider unless a specific community abstraction earns its extra dependency. None of these source reads establishes a tested Go-backed Droid route.

## OpenCode Go through Droid

- Official Go supports third-party coding agents; use a legitimate Console API key and the exact documented Go protocol route. A CLI Console OAuth login is not proof of a reusable BYOK key.
- Identify the harness honestly via User-Agent and send a stable `x-opencode-session` per actual conversation, reused on retries. A constant header in a global custom-model entry does not isolate concurrent T3 conversations. Verify effective session attribution before claiming multi-session support; use documented per-process config or a bounded loopback adapter only where needed and authorized.
- Keep Factory platform authentication separate from OpenCode model-provider authentication. Factory BYOK support does not prove the Node SDK works without Factory credentials.
- Preserve Go routing and existing billing protections; do not switch to PAYG, enable overages or buy access to make a smoke pass.
- Verify a bounded exact-route generation and real tool-call streaming, resume, cancellation and permission handling before acceptance. Keep keys out of frontend bundles, source, arguments and logs.

## Compliance assessment

Distinguish documented integration support from a blanket contractual clearance. Factory explicitly documents BYOK and its individual terms license use in accordance with documentation; Go explicitly documents other coding agents, honest User-Agent and conversation headers. However, OpenCode's retrieved general Terms of Use also contain a broad restriction on automatically/programmatically extracting data or Output. Report that ambiguity rather than declaring unconditional ToS compliance or assuming the documentation legally overrides it. For strict certainty, obtain provider confirmation for ordinary Droid BYOK inference. Keep legitimate platform/provider authentication, actual coding workloads, rate/account limits and account-specific policies intact; never spoof a validated client or bypass access gates.

Terms sources:
- https://opencode.ai/legal/terms-of-service
- https://factory.ai/legal/terms-individual

Sources:
- https://docs.factory.com/sdk/typescript
- https://docs.factory.com/sdk/python
- https://docs.factory.com/model-independence/byok
- https://opencode.ai/v2/docs/console/harnesses
- https://opencode.ai/docs/go/
