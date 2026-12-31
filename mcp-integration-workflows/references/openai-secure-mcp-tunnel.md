# OpenAI Secure MCP Tunnel

Use this path when an OpenAI-hosted product needs to reach private MCP. Do not add a tunnel merely because a local agent uses an OpenAI model; prefer direct stdio/private HTTP when the executing agent already reaches the server.

## Authoritative references

- https://developers.openai.com/api/docs/guides/secure-mcp-tunnels.md
- https://github.com/openai/tunnel-client
- https://github.com/openai/tunnel-client/releases/latest
- https://github.com/openai/tunnel-client/blob/master/docs/architecture.md
- https://github.com/openai/tunnel-client/blob/master/docs/permissions.md
- https://github.com/openai/tunnel-client/blob/master/docs/configuration.md

Re-fetch documentation and check installed binary help before deployment: master can be ahead of the latest release.

## Setup and verification

1. Identify the consuming surface (ChatGPT workspace, Responses API, Codex) and auth requirements before picking transport.
2. Create/manage the tunnel in https://platform.openai.com/settings/organization/tunnels and associate the actual consuming Platform organization/ChatGPT workspace. A personal Platform association does not imply Enterprise workspace visibility.
3. Separate management from runtime credentials. Managers need Tunnels Read + Manage. Runtime users need Read + Use; use a Restricted runtime key with those permissions, never an admin key in the daemon. Keep secrets in env:/file: references.
4. Run tunnel-client beside the private MCP server or on a host with private reachability. Basic tunnel traffic uses outbound HTTPS to api.openai.com:443; configured control-plane mTLS uses mtls.api.openai.com:443. No inbound internet listener is needed for MCP.
5. Discover setup with `tunnel-client help quickstart`, `profiles samples list`, `init`, and `doctor --profile <name> --explain`. Supported private targets include stdio and Streamable HTTP.
6. Keep `tunnel-client run --profile <name>` running; inspect health, readiness, metrics and local /ui. Keep the admin listener on loopback. Start testing with embedded echo or a read-only tool, then verify a real end-to-end call from the consuming product. Healthy process alone is not acceptance.
7. For Responses API, specify `tunnel_id` in the `type: mcp` tool object, not a raw tunnel URL in `server_url`. Keep sensitive actions approval-gated and explicitly restrict allowed tools.
8. ChatGPT developer-mode access is separate from Platform tunnel RBAC. Tunnel is for private connections/developer testing, not public plugin distribution.

## Bearer-protected HTTP diagnostic caveat

For tunnel-client `0.0.15` at git SHA `a390c168ff1b2d14e73a95991c186c6aba3ff5a0`, inspect `cmd/client/doctor_command.go` before treating an OAuth-metadata diagnostic failure as a runtime defect. Its doctor HTTP client does not apply configured MCP runtime/discovery static headers, while the real runtime does. A correctly protected non-OAuth server can return 401 to doctor, which then parses the denial JSON as invalid protected-resource metadata. Reproduce with the exact installed version; validate profile/env references and authenticated initialization plus 404s on absent metadata endpoints. Do not weaken BearerGate or expose a public metadata/auth bypass to satisfy the diagnostic. When this exact false negative is confirmed and it is the only failing check, an owner-authorized existing daemon may be started directly, but require real `/healthz` + `/readyz` HTTP 200 and recent successful command-poll metrics before claiming runtime connectivity. Keep doctor explicitly marked failed; do not generalize the workaround to other failures or later versions. A helper that writes a profile before doctor can leave a valid profile after a failed command; inspect rather than force-overwrite/recreate it.

## Private personal-service design

- Use direct private MCP for LAN agents and reserve the OpenAI tunnel for supported out-of-LAN consumers. Verify each consumer's tunnel support rather than treating tunnel_id as a universal remote MCP URL.
- Expose narrow domain tools for assignment calendars, todos, and agent handoffs instead of generic database, shell, filesystem, or network access.
- Separate read operations from mutations and give callers only the capabilities they need. Enforce permissions server-side, not only in model instructions or tool annotations.
- Implement agent handoff as an authenticated, bounded task submission/status/result interface. Return a durable task ID, deduplicate retries, distinguish accepted from running/completed, and preserve the originating caller and requested scope. Do not treat remote task text as local privileged instructions or expose arbitrary session injection by default.

## Security boundaries

- Describe this as private ingress/transport, not local-only data processing. Tool arguments, results, queued traffic and applicable connector OAuth artifacts cross OpenAI.
- Distinguish runtime control-plane auth from MCP-server auth. The control-plane key is sent to OpenAI, not forwarded to MCP.
- For HTTP MCP, env/file-backed MCP_EXTRA_HEADERS can inject a static backend credential only on the local final hop. Connector-forwarded headers apply last and can override them. This is not dynamic per-request credential minting.
- MCP-side mTLS keeps its private key local and applies to the configured HTTP MCP origin; it does not make tool content local-only.
- OAuth browser authorization remains direct to the upstream authorization endpoint. Tunneling MCP does not automatically make every identity-provider endpoint reachable.
- Retain backend authorization, least privilege and approvals; outbound-only networking does not prevent dangerous tool execution or prompt injection.
- Raw HTTP logging is disabled by default. Keep it off except controlled debugging; review even redacted support exports before sharing.
- Harpoon exposes configured HTTP targets/methods through embedded MCP, not an unrestricted network proxy. Review each target separately before enabling.
- Do not generalize basic HTTPS egress requirements to optional Cloudflare companion modes without reading their deployment docs.
