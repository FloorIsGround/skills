# Provider settings and private device access

Load only for a user-authorized provider-configuration or remote-device task. These are local operating notes, not delegation prerequisites. Check the current UI, CLI, topology and capability schemas before using remembered selectors, addresses or model identifiers. Network changes, pairing and account operations retain the actual task's authority boundaries.

## Provider model allowlist via Settings UI

When the user asks to open T3 Settings and allow a model in a provider (for example OpenCode), do it through the UI they named, then verify outside the UI — do not edit `settings.json` behind the running server.

1. **Pair to the web UI if needed.** The local web UI (`http://127.0.0.1:3773/`) gates on a one-time pairing token. Mint it with `~/.local/bin/t3 pair --ttl 10m`, keep it unprinted, and enter it in the Pair dialog (fill the input by its placeholder, not a guessed selector). Token is one-time; a generated QR/pair file is not a substitute for reading it back.
2. **Navigate Settings > Providers.** The gear is bottom-left in the sidebar; Providers is under Agents. Click the provider row's select control (`button[aria-label="Select OpenCode"]` pattern) — the row itself does not expand reliably. Selection sets `aria-pressed=true` and renders the Models section below the list; scroll into view rather than scrolling the whole page.
3. **Decide hidden vs. absent.** First check whether the model is already listed and hidden (toggle off = “Hidden from picker”), and whether the provider CLI lists it (`opencode2 models`). A model can be in the provider CLI and absent from T3's catalog (no DOM text, `orchestrator_capabilities` search empty) — then there is no toggle to flip.
4. **Add a missing model as custom.** In Models, click **+ Add custom model**, fill the inline input found by `placeholder='openai/gpt-5'` (the only field; format is `provider/model-id`), and click **Add**. The new row appears in the shown section.
5. **Allow it in the picker.** Confirm its “Show … in the model picker” toggle is `checked=true` (blue/ON). The models·hidden count should move by one shown (e.g. 68·66 → 69·66 for the first added model).
6. **Verify three ways, report all three:** UI screenshot (row visible, toggle ON), `~/.t3/userdata/settings.json` read-back (`providerInstances.<provider>.config.customModels` contains the exact ID and it is absent from `hiddenModels`), and live `orchestrator_capabilities` search returning the model with its options. A UI row alone is not proof the catalog accepted it.

Pitfall: do not fill “the last input” on the Providers page — it contains hidden config inputs (binary path, server URL, health interval, compact-thread select) and filling by position corrupts an unrelated setting because several inputs share type/value shapes. Address the custom-model input by its exact placeholder and verify the field's value before clicking Add.


## Android access over Tailscale

- Use the official Android package `com.t3tools.t3code`. Install Tailscale (`com.tailscale.ipn`), join the host's existing tailnet and connect; no exit node is required for private T3 access. Android normally permits only one active VPN, so flag conflicts with another phone VPN.
- Prefer an existing authorized subnet router over adding a second Tailscale connection to the T3 host. For example, if a LAN gateway (`<gateway-host>`, e.g. `192.0.2.1`) already routes `192.0.2.0/24`, a phone can reach the T3 host (e.g. `192.0.2.10`) by its LAN address while the workstation's Tailscale client stays disconnected. Check the router's current online state/approved route and T3's actual LAN listener separately. Do not confuse selecting an Internet exit node with using its subnet route, or add Serve/direct host membership merely because that host's client is stopped.
- Check actual host state before promising reachability: `tailscale status --json`, narrowly filtered `tailscale debug prefs`, `tailscale serve status`, and the live T3 listener. `t3 status --json` can report saved LAN access enabled while the running server remains bound to `127.0.0.1:3773`; saved settings do not prove remote access. Do not restart active T3 merely to apply that flag.
- For an already-running loopback server, current upstream docs support `t3 pair --tailscale` to add private Tailscale Serve HTTPS and mint a one-time pairing link without restarting T3. Verify current CLI help, host connection, existing Serve mappings and tailnet policy first. This mapping persists and is not public Funnel. Obtain scope authorization before enabling networking or minting credentials; keep pairing tokens out of diagnostic output and pair each device separately. Read back the exact Serve target after changing it; phone connectivity remains unverified until the client connects.
- Distinguish joining Tailscale from choosing an exit node. Do not enable the workstation's remembered exit node, route all traffic through the home gateway, or change subnet-router preferences just to connect a phone. Offer the host-side changes while the user performs the phone login; do not assume login or VPN approval completed.
- Authoritative setup references: `https://github.com/pingdotgg/t3code/blob/main/docs/user/remote-access.md` and `https://tailscale.com/kb/1079/install-android`.

