# Read-only Pterodactyl console integration

## Discover before connecting

- Research the actual provider's documentation and deployed version; an upstream route is not proof a provider exposes it. Confirm your provider's panel URL (for example `https://<panel-host>`), Client API key documentation, and any third-party Pterodactyl extensions before live access.
- Use the Client API, not Application API or daemon/node credentials. A dedicated subuser's permissions, not intent to issue only GETs, should bound an API credential. Many hosts explicitly warn about broad account-key authority.

## Upstream 1.x protocol baseline

Verified against Panel `90b2aa87469da4fffd941b3c99f3c1ca48a01b78` and Wings `747bc4393daf5d95fdf61d76382f5e23749cffe9`; recheck for another deployment.

- `GET /api/client/servers/{server}/websocket` returns `data.token` and `data.socket`. Upstream JWT lifetime is ten minutes. Use returned socket ending `/api/servers/{full-uuid}/ws`; validate secure scheme and approved node mapping, never invent node/port.
- Set WebSocket Origin to the actual panel origin, as Wings checks it. Do not alter node origin configuration.
- Send `{"event":"auth","args":["<adapter-held JWT>"]}` and await `auth success`. This registers live console listeners; receive `console output`, `status`, and `stats`.
- `{"event":"send logs","args":[]}` reads a configured recent tail only while the container runs. It is not a game command, arbitrary history search or durable replay. No stable cursor/event ID is guaranteed. Track gaps and do not claim exact deduplication from identical strings.
- Refresh token through the same client endpoint and resend `auth`. Handle token expiring/expired and jwt error plus bounded proactive expiry fallback. The inspected code checks every 30 seconds and warns within 60 seconds, despite stale comments saying three minutes. Trust executable implementation, not comments.
- Require `websocket.connect`; exclude `control.console`, `control.start`, `control.stop`, `control.restart`. Outbound event allowlist must exclude `send command` and `set state`. Never verify denied control by attempting a mutation on a live server.

## Historical files and SFTP

- Check the host's SFTP documentation for host/port/username under server Settings and whether the SFTP password shares the game-panel password. Prefer a dedicated limited subuser over reusing the owner's panel password, using selectable server permissions where supported. Do not assume SSH-key support or read-only SFTP enforcement from upstream behavior: confirm the deployed panel. Retain owner credentials in your personal secrets store and provision only the scoped automation subuser secret for tooling. Never paste provider passwords into chat, source, ordinary .env files or tool output.

- Candidate reads: `GET /api/client/servers/{server}/files/list?directory=<encoded-directory>`, `/files/contents?file=<encoded-file>`, and `/files/download?file=<encoded-file>`. File contents has the panel's maximum editor-size limit; download returns a secret signed URL. Keep signed URLs inside the adapter and use exact path/host allowlists and byte/time caps.
- `file.read` means directory listing; `file.read-content` grants contents/download; `file.sftp` enables SFTP under other assigned file permissions. Provider-wide file-read permissions may expose unrelated secret files, not just logs. Verify actual fork enforcement and supplement with client-side path restrictions.
- Avoid treating GET as literally zero side effects: file read/download requests may create panel audit records and consume I/O. One bounded subscription is preferable to aggressive polling or repeated huge growing-log downloads.
- Do not use `/activity` as game runtime logs or mistake daemon `GET /api/servers/{uuid}/logs` for a tenant endpoint; the latter requires daemon authorization.

## Shared human/agent SFTP clients

- Distinguish per-server SFTP sessions from shared account identity. Subuser grants are often configured per server; invite the same dedicated account to multiple approved servers instead of assuming a separate account/password is required for each. Keep each server's exact Settings endpoint/username and host key separately. Standard Wings SFTP validates a server-qualified username and resolves the authenticated connection to one server, not an account-wide filesystem; verify your host's deployed details before connecting.
- Filestash is a self-hosted browser file manager with SFTP and a documented MCP gateway: https://www.filestash.app/docs/guide/mcp-gateway.html . The gateway exposes storage operations, including mutations; constrain upstream permissions and review offered tools before agent use. Its pricing comparison currently lists SFTP, API and MCP in self-hosted Hobby (up to three users), but fine-grained authorization/RBAC is Enterprise: https://www.filestash.app/pricing/ . Compare the HTML check/close icons when extracted tables lose those indicators. Do not assume free-tier per-agent granular ACLs or native secrets-store integration. Public documentation is not an authenticated integration test.
- Rclone is an alternative shared engine: SFTP backend, browser GUI, CLI and RC HTTP API (https://rclone.org/sftp/ , https://rclone.org/gui/ , https://rclone.org/rc/). It is not necessary to add MCP merely to automate its CLI/API. Explicitly configure host-key validation, which is off by default, and disable remote shell/hash probing for SFTP-only hosting. Keep GUI/RC authenticated and private; they can expose local files and mutating operations. Rclone's obscured stored passwords are not a vault replacement.
- Treat secrets-store-to-client credential injection as a separate integration gate. Preserve credentials outside model-visible arguments, transcripts and ordinary config/source files; follow your secrets store's provisioning workflow before provisioning. Never silently install a client, connect a real server or enable persistent ingestion during option research.

## Project continuity

Store ticket-specific discovery notes and scope documents inside your investigation workspace (for example `<server-dir>/research/` and `<server-dir>/plans/`). Keep existing ticket integrations unchanged, and defer any external error/stacktrace source until authorized access is available rather than guessing its identity/API or duplicating ingestion automatically.

Public source research did not authorize live hosting access, credential acquisition, persistent ingestion or server changes. Reconfirm one exact server, sample window, retention/redaction and secure least-privilege handoff before a bounded live read.
