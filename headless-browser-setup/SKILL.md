---
name: headless-browser-setup
description: "Use when browser-exec fails with chrome-not-running."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  tags: [browser, headless, chrome, cdp, browser-harness]
---

# Headless Browser Setup for browser-harness

## When to Use

Use this when the browser-exec tool fails on a Linux host with `chrome-not-running` or `DevToolsActivePort not found`, especially on headless/SSH shells where `$DISPLAY` is empty. Skip it when a plain HTTP fetch can read the page.

The browser_exec tool drives Chrome via the browser-harness CLI (uv tool `browser-use`). On a headless shell (no `$DISPLAY`, e.g. SSH session or service), the harness cannot open desktop Chrome and fails with:

```
browser-harness: fatal: chrome-not-running: no supported Chromium-family browser is running -- start Chrome, then retry
```

## Root cause

- The harness scans standard profile dirs (`~/.config/google-chrome`, `~/.config/chromium`, etc.) for `DevToolsActivePort`; a Chrome started with a custom `--user-data-dir` (like `/tmp/...`) is invisible to it (`supported_browser_running()` returns False).
- No `$DISPLAY` on the shell means desktop Chrome cannot start at all.
- The daemon does not auto-start; `ensure_daemon()` spawns it, but it fails with the chrome-not-running error before it can attach.

## Fix (dedicated automation Chrome + BU_CDP_URL)

1. Launch headless Chrome with remote debugging on a dedicated profile (background via terminal `background=true`, NOT nohup/&):
```bash
google-chrome --headless=new --remote-debugging-port=9222 --user-data-dir=/tmp/headless-chrome-profile --no-first-run --no-default-browser-check --disable-gpu about:blank
```
2. Verify the port is listening:
```bash
ss -tlnp | grep 9222   # => LISTEN ... chrome
```
3. Spawn the harness daemon with `BU_CDP_URL` pointing at the automation Chrome (background=true):
```bash
BU_CDP_URL="http://127.0.0.1:9222" PATH="$HOME/.local/share/uv/tools/browser-use/bin:$PATH" python3 -m browser_harness.daemon
```
   - `BU_CDP_URL` makes `BROWSER_KIND="cdp"`, the officially supported dedicated-automation-Chrome mode, which also skips the chrome://inspect "Allow remote debugging" popup dance.
4. Smoke test:
```bash
BU_CDP_URL="http://127.0.0.1:9222" browser-harness <<'PY'
new_tab("https://example.com")
wait_for_load()
print(page_info())
PY
```
5. `browser_exec` tool calls now work against the live daemon (it is a persistent Unix socket service at `~/.config/browser-harness/runtime/bu-default.sock`).

## Verification

- `browser-harness --doctor` should show `[ok] chrome running` and `[ok] daemon alive` / active browser connections.
- `page_info()` returns a real dict (`{'url': ..., 'title': ...}`) not an error.

## Pitfalls

- The daemon inherits env at spawn: if you start it via a Hermes terminal background process, the command MUST set `BU_CDP_URL` inline, or the daemon falls back to local Chrome discovery and dies with chrome-not-running.
- If `BU_CDP_URL` is unreachable, the daemon retries for 30s then raises `BU_CDP_URL=<url> unreachable after 30s`.
- Headless Chrome and the daemon do NOT survive reboot: relaunch both after a boot (or wrap in a systemd user service for persistence).
- On a desktop session with a real DISPLAY, no setup is needed: harness attaches to the already-running desktop Chrome.