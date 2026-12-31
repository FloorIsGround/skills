# SSRF-safe fetch service port (TS `fetch` → Python httpx) + Docker sandbox runner

Condensed from hand-porting `src/query-agent/services/fetch.ts` (29 tests)
and `sandbox-runner.ts` (11 tests) after both batch subagents died on
Cloudflare 524s without writing files. Behavior must match Node `fetch`
byte-for-byte in messages and limits.

## Injectable transport (Python analog of stubbing `globalThis.fetch`)

The TS tests do `vi.spyOn(globalThis, "fetch")`; the Python port needs the
same seam:

```python
class FetchResponse(Protocol):
    @property
    def ok(self) -> bool: ...          # @property in the Protocol, NOT plain
    @property
    def status(self) -> int: ...       # attrs — read-only impls fail invariance
    @property
    def status_text(self) -> str: ...
    @property
    def url(self) -> str: ...
    def headers_get(self, name: str) -> str | None: ...
    def body_stream(self) -> Any: ...  # async iterator of bytes
    async def close(self) -> None: ...

TransportFn = Callable[[str, dict[str, str]], Awaitable[FetchResponse]]
_transport: TransportFn = _httpx_transport   # monkeypatch this in tests
```

Also import the SSRF validator into the port's namespace
(`from ...network_policy import validate_url`) so tests
`monkeypatch.setattr(fetch_module, "validate_url", stub)` — matching the TS
`vi.mock("./network-policy")`.

## httpx specifics that matter

- **Client ownership:** with `async with httpx.AsyncClient(...)` the client
  closes when the transport returns, killing the stream. The transport must
  create the client, return an adapter that OWNS both client + response, and
  close both in `adapter.close()` (called by the handler's `finally`).
- **Streaming is the default** in async httpx: `client.get()` does NOT
  pre-read the body; `response.headers` is available immediately and
  `response.aiter_bytes()` streams — exactly what a byte-cap reader needs.
- **Manual redirects:** `follow_redirects=False`, then a recursive
  `_follow_redirects(url, count)` that on 3xx (excl. 304/306) reads
  `Location`, resolves via `yarl.URL(base).join(yarl.URL(location))`, rejects
  `user`/`password` in the redirect, SSRF-validates the hop, closes the
  intermediate response, recurses with `count + 1` (limit 5). Redirect
  rejections are raised as exceptions → wrapped `Fetch error: …`, matching
  the TS outer catch.
- **Byte cap:** check `content-length` header FIRST (pre-fetch reject with
  `Response body too large: …`), then stream with `aiter_bytes()` and raise
  mid-stream when `total > MAX_BODY_BYTES` (`…exceeded … during streaming`).
  Decode `b"".join(chunks).decode("utf-8", errors="replace")` (TextDecoder
  default, non-fatal).
- **Timeout mapping:** per-request `timeout=TIMEOUT_MS/1000`; catch
  `httpx.TimeoutException` → raise a `FetchTimeoutError` sentinel → handler
  returns `Fetch timed out after N seconds.` (the TS AbortError branch).
- **Empty-host trap:** `yarl.URL("http://")` constructs with `host=None`
  where Node `new URL` throws — guard `if not parsed.host: invalid URL`
  in the handler before transport.
- **Catch-all parity:** the TS handler catches EVERYTHING with
  `catch (err) { return "Fetch error: ${msg}" }` (timeout branch first).
  Narrow catch types let raw network errors escape; use
  `except FetchTimeoutError: …` then `except Exception as err: return
  f"Fetch error: {err}"` with `# noqa: BLE001`. Keep the TS's inner narrow
  catch (body-read errors → `Error: ${msg}`) where the reference has one.

## Docker sandbox runner

- `SANDBOX_SECURITY_ARGS` is the security profile — transcribe byte-identically
  (`--network none --read-only --memory 256m --memory-swap 256m --pids-limit
  50 --cpus 0.5 --cap-drop ALL --security-opt no-new-privileges --user
  65534:65534`).
- Container names: `crypto.randomBytes(8).toString("hex")` →
  `secrets.token_hex(8)` → `sandbox-<hex>`.
- Liveness probe `process.kill(pid, 0)`: `os.kill(pid, 0)` succeeds → alive
  (keep container); `ProcessLookupError` (ESRCH) → orphan (remove);
  `PermissionError` → alive (other user). Used by orphan cleanup.
- Timeout detection: Node execFile sets `killed=true` + `signal="SIGKILL"` on
  timeout; the runner returns an error object with those flags and the caller
  raises a `timedOut` sentinel. `asyncio.wait_for(process.communicate(...))`
  → `TimeoutError` → kill + reap.
- Cleanup `docker rm -f` runs in `finally` on EVERY exit path (success,
  error, timeout) and suppresses all errors so the primary result is never
  masked.
- Injectable `ExecRunner` (async callable returning `(err, stdout, stderr)`)
  mirrors the TS `vi.fn()` injection — tests never need Docker.
