# Fleet Health Reports — deterministic multi-machine status + LAN serving

The pattern for a private LAN: a **deterministic (no-LLM) health collector** that
snapshots N machines into self-contained HTML, plus a **LAN static server with HTTP Basic Auth**.
This is the concrete realization of the "status collector + canonical registry" architecture
recommended in the parent skill's section 9.

Example deployment:
- root: `<data-dir>/reports/` — collector `collect_health.py`, `audits/`, `history/<date>/`, `past/`
- server: `reports-server.service` (user unit), port 8930, all interfaces
- schedule: `reports-daily.timer` (daily 06:00, `Persistent=true`), oneshot service runs the collector
- passphrase: `~/.config/reports-server.env` (mode 0600), `REPORTS_PASS=...`
- user linger must be `yes` for the units to survive reboot

## Layout

- `index.html` — regenerated every run; lists audits, history, past reports
- `audits/<date>-<topic>.html` — narrative, human/agent-authored reports (the deep dives)
- `history/<date>/index.html` — deterministic snapshots; prune older than N days (30 used)
- `past/` — older markdown reports colocated so everything is in one served place
- Serve ONLY this tree. Never put the collector script, secret files, or tools inside it —
  they would be served too (directory listings or direct paths).

## Collector design (stdlib only — no requests, no LLM)

- Local commands via `subprocess.run(shell=True)`; remote via
  `ssh <opts> <shlex.quote(remote_cmd)>`.
- **Quoting pitfalls (all hit live):**
  - NEVER quote the remote command with Python `repr()` / `f"{cmd!r}"` — embedded single
    quotes break the local shell with "Unterminated quoted string". Use `shlex.quote()`.
  - Keep remote banner commands free of **nested double quotes**: a `"` inside `awk` inside
    `$(...)` inside `echo "..."` terminates the echo string on the remote shell. Print
    space-separated fields and reformat in Python (e.g. `awk '{print $2, $5, $4}'` → split →
    "63G total, 90% used, 6.1G free").
  - End the banner with `; true` so a missing tool on a host (e.g. no docker on a router
    node) does not make the whole command exit non-zero.
  - Mark a host "unreachable" only when output is empty AND rc != 0 (or timeout). If you got
    a `hostname=` line back, parse whatever arrived and don't drop the card.
- **Per-machine probes must run ON the remote** (pass the ssh command into `probe_url`).
  Probing `127.0.0.1:<port>` from the collector host hits the *local* service on that port —
  in this fleet the local simple-calendar-proxy answered 404 for honcho's /health, producing
  a false FAIL.
- Health-badge logic: OK for `200`/`302`/`0`/`OK`, FAIL otherwise. Keep it coarse.
- Machine-specific rows: honcho queue + deriver error count (docker logs grep), Mullvad
  health (script exit code), system DNS upstream (see below), WG handshake age (parse the
  raw timestamp in Python — `wg show wg-mullvad latest-handshakes` has **no header line**,
  data is on line 1).
- After any fleet cleanup or maintenance, re-run the collector so the snapshot reflects
  reality, and probe the affected services (e.g. honcho `/health` + `docker ps`) to prove
  nothing broke.

## Auth + serving wrapper (`templates/serve_reports.py`)

`python3 -m http.server` supports neither auth nor disabling listings natively — subclass
`SimpleHTTPRequestHandler`:

- Basic Auth gate in `do_GET`/`do_HEAD` before `super()`; constant-time compare with
  `hmac.compare_digest`; 401 + `WWW-Authenticate: Basic realm=...` on failure.
- Override `list_directory` → 403 (no auto listings; only explicit files).
- Passphrase via systemd `EnvironmentFile` (mode 0600), never hardcoded; refuse to start if unset.
- `directory=ROOT` keeps SimpleHTTPRequestHandler's traversal filtering (plain and
  URL-encoded `..` both neutralized — verify with curl probes).

Post-deploy verification (curl):
- no creds → 401; wrong pass → 401; right pass → 200 (index, audit, md)
- directory path → 403; traversal probes (`/../../../../etc/passwd`, `%2e%2e` variants) → 404
- re-test over the LAN IP, not just loopback

Caveat to disclose: Basic Auth over plain HTTP = base64 on the wire, sniffable. Fine as a
convenience gate on a trusted LAN (consistent with the fleet's LAN-trust posture); needs TLS
(reverse proxy / Tailscale Serve) for real privacy.

## Pitfalls

- `tailscale dns status` can report "reading the system DNS configuration is not supported
  on this platform" (D-Bus mode) — health checks must verify the real invariant (resolved's
  global upstream + a live query egressing via the tunnel) instead of parsing Tailscale
  output. See the `vpn-exit-node-operations` skill for the full DNS topology.
- The collector and the served tree should be reviewed for secret leakage: grep served files
  for key/token/password patterns after adding new report content (the July markdown reports
  described a stale token's existence but never printed its value — check yours).
