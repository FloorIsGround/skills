# Temporary LAN Exposure for Split Frontend/Backend Dev Services

Use this when a browser frontend (for example Vite) talks directly to a
separate HTTP/WebSocket backend and must be opened from another LAN machine.

## Core invariant

Rebinding only the frontend is insufficient. A frontend built with
`127.0.0.1` backend URLs makes a remote browser call the remote machine's own
loopback. The frontend listener, compiled/runtime backend URLs, and backend
listener must all be LAN-reachable.

## Workflow

1. Discover the current LAN address, listeners, exact owning process trees,
   working directories, and launch commands. Do not use a remembered address.
2. Inspect whether backend endpoints come from build-time variables, runtime
   configuration, or a dev proxy. Preserve the complete WebSocket path.
3. Prefer binding temporary services to the specific LAN address rather than
   `0.0.0.0` when only one trusted subnet needs access.
4. Rebuild/reconfigure the frontend with LAN-visible HTTP and WebSocket URLs.
5. Replace listeners by exact PID/process tree, not broad process-name kills.
   Start the backend from its repository root and Vite from its frontend
   workspace.
6. Verify CORS against the actual frontend origin and validate both HTTP and
   WebSocket behavior.
7. Check listeners and health locally through the LAN address, then probe both
   ports from a second LAN host. A same-host LAN-address request does not prove
   firewall ingress.
8. In a real browser at the LAN URL, confirm resources/history target the LAN
   backend, live WebSocket state appears, real data loads, and the console is
   clean.
9. Report whether jobs are temporary or boot-persistent. Do not silently turn
   a requested dev server into a systemd service.

## Verification contract

- Intended LAN address and ports are listening.
- Frontend and backend return successful responses via that address.
- A second LAN machine reaches both ports.
- Browser requests use the LAN backend rather than loopback.
- WebSocket status is live and historical data appears.
- Processes remain running after probes.

## Pitfalls

- Exposing Vite while leaving the backend loopback-only.
- Rebuilding with LAN HTTP but a loopback or path-incomplete WebSocket URL.
- Inferring firewall behavior from service state instead of an external probe.
- Treating HTTP/CORS success as proof that WebSocket traffic works.
- Calling an agent-tracked preview process durable or boot-persistent.
