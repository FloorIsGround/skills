# Orchestrator PR — Agent-Provider Support Security Review (read-only)

Second review pass over the same PR as `large-pr-ux-audit-worked-example.md`, but the
**security** angle: command/path injection, auth/boundary, env propagation, remote
gateway trust, secrets exposure, SSRF/path traversal, approval bypass. The other
reference covers the UX/status-string audit; this one is the security checklist
worked against the same surface. Both share the technique of using
`git diff <base>..HEAD --stat` when the PR head SHA is not a local ref (use the
`review/pr-NNNN` branch; HEAD sits on top of base).

## Scope
232 files / ~38K insertions: Hermes Work (Serve WebSocket gateway) + Hermes-in-Code
(ACP stdio) providers, contracts, migrations, web settings (cron/skills), assets,
MCP credential hardening. Reviewed: `HermesConnectionSecurity.ts`,
`HermesGatewayClient.ts` (full), `HermesServeRuntime.ts`, `HermesDriver.ts`,
`HermesServeAdapterV2.ts` (full), `HermesCron.ts`, `HermesSkills.ts`,
`HermesProviderDirectory.ts`, `HermesSessionCatalog.ts`, `HermesImportHydration.ts`,
`HermesHistoryNormalization.ts`, `HermesAcpDriver/Support/Provider`,
`AssetAccess.ts`, `attachmentStore.ts`, `ws.ts`, `server.ts`, `http.ts`,
MCP registry/context diffs, contracts (`settings.ts`, `chatAttachment.ts`,
`rpc.ts`), `packages/shared/src/shell.ts`, conformance script.

## Verdict
**No exploitable command/path injection, SSRF, auth/approval bypass, or secrets
disclosure found.** Remote gateway path is deliberately dead code. Two
recommendations (below) are hardening, not exploits.

## Findings (file:line evidence)

1. **Env inheritance breadth — Low/Med, recommend allowlist.**
   `HermesServeRuntime.ts:161-164` spawns `hermes serve` with
   `{...process.env, HERMES_DASHBOARD_SESSION_TOKEN}` (extendEnv:false) where the
   base is `mergeProviderInstanceEnvironment(environment)` = full server
   `process.env` + provider env (`HermesDriver.ts:489`,
   `apps/server/src/provider/ProviderInstanceEnvironment.ts`). Same for ACP
   (`HermesAcpSupport.ts:36-42`, `AcpSessionRuntime` re-merges `process.env`).
   The long-lived third-party child can read every host secret (DB creds, API
   keys, relay tokens) and exfiltrate via its own `/debug` upload.
   *Remediation:* whitelist env keys passed to the agent subprocess.
   This is the #1 generic finding for this class of integration — check it first.

2. **Gateway token in WS query string — Low, accepted risk.**
   `HermesGatewayClient.ts:1608-1623` (`authenticatedEndpoint`) appends
   `?token=<secret>` to the WebSocket URL. Protocol-required; sanitized in logs
   (`sanitizeHermesEndpoint` redacts query params, used at :450/:1584-1592).
   Residual: URL may appear in OS process listings. Fine for loopback; would need
   re-review if remote wss is ever enabled.

3. **Remote gateway = fail-closed dead code — design gate, not a vuln.**
   `HermesConnectionSecurity.ts:127-179`: remote requires global kill-switch +
   per-instance opt-in + distinct pairing token + valid SHA-256 fingerprint, then
   *still* returns `remote_verification_unsupported` because the transport cannot
   verify the fingerprint. `HermesGatewayClient.ts:1612-1614` hardcodes
   `remoteGloballyEnabled:false`. All consumers re-run the assessment
   (`HermesProviderDirectory.ts:90-116`, `HermesSessionCatalog.ts:96-110`). No
   bypass found via cron/skills/import.

4. **Managed-process launch constraints — safe.** Host/port come from
   `localServeTarget` (loopback hosts only, port 1-65535,
   `HermesServeRuntime.ts:84-97`); argv-array spawn, no shell on POSIX
   (`packages/shared/src/shell.ts` `resolveSpawnCommand` = `shell:false` non-win32;
   Windows `.cmd/.bat` shims get `escapeWindowsShellArg`). Cron schedule/prompt are
   JSON-RPC strings, never shell args.

5. **Path traversal / SSRF — well defended, no vector.**
   - Browser artifacts: `AssetAccess.ts:147-162` (`normalizeBrowserArtifactFileName`
     rejects `/`, `\`, NUL, leading dots, non-image/video ext), `:164-201` open with
     `O_NOFOLLOW` on fd then stream; claims HMAC-signed + 1h TTL (:52, :447).
   - History media import: `HermesHistoryNormalization.ts:464-572` — absolute path,
     NUL check, lexical + canonical (`realpath`) containment vs approved roots
     (hermes cache dirs + `HERMES_MEDIA_ALLOW_DIRS`), `O_NOFOLLOW`, inode/dev/size
     recheck after open (TOCTOU), magic-byte sniffing, size caps. Failure ⇒
     `[X unavailable]` placeholder, never disclosure.
   - Workspace-file assets: realpath containment + `..` rejection
     (`AssetAccess.ts:203-228`, `:514-543`).
   - Attachments: stored under server-generated ID only; filename never hits the
     filesystem path (`attachmentStore.ts:87-104`); served `.bin`/fixed-ext +
     `nosniff` so `foo.html`/`x.svg`-named uploads can't stored-XSS
     (`http.ts:204-210`). Attachment name schema rejects `/`, `\`, control chars
     (`chatAttachment.ts:26-29`).

6. **Auth/boundary of new RPC — consistent.** `hermesCron*`, `hermesSkills*`,
   `hermesSessions*`, `hermesHistoryReset` mapped to AuthOrchestrationReadScope /
   AuthOrchestrationOperateScope (`ws.ts:346-354`). Capability fail-closed
   (`HermesSkills.ts:100-116`, `HermesCron.ts:84-123`,
   `HermesSessionCatalog.ts:14-35`, `HermesProviderDirectory.ts:75-88`). Mutation
   operationId fences; indeterminate ⇒ writes blocked until reconciled
   (`HermesGatewayClient.ts:565-568`). Skills inspect rendered via
   `JSON.stringify` in dialog (`HermesSkillsSettings.tsx:245`); only
   `dangerouslySetInnerHTML` in the app is a hardcoded SVG constant
   (`SkillInlineText.tsx:84`).

7. **MCP credential hardening (part of PR) — improvement.** Credentials now
   audience-scoped + capability-restricted (`McpSessionRegistry.ts`,
   `McpInvocationContext.ts`); hermes lease verified to be session-scoped with
   expected tool (`HermesServeAdapterV2.ts:2230-2239`).

## Reusable checklist distilled from this review (agent-provider integration security)

- Subprocess env breadth first (full server env → third-party agent binary).
- Endpoint/connection assessment: loopback-only enforcement, credential-in-URL
  rejection, token sanitization in logs, remote fail-closed with fingerprint.
- New RPC methods: explicit auth scope (read vs operate) + capability-gated,
  fail-closed on legacy/no-negotiation.
- Mutation idempotency: operationId fences + indeterminate-blocks-writes.
- Asset serving: signed TTL tokens, filename normalization (separators/NUL/dot),
  O_NOFOLLOW fd, canonical realpath containment, inode/dev/size recheck, magic-byte
  sniffing, size caps, fixed-ext + nosniff serving.
- Gateway-supplied paths: only read from approved roots; never trust raw paths.
- Distinguish design tradeoffs (fail-closed gates, loopback-only auto-start) from
  actual vulnerabilities in the final report.
