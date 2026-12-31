# Desktop OAuth privacy and egress review

Use when a desktop client requests broad account permissions or the user asks whether account data leaves the application.

## 1. Pin the evidence

1. Resolve the release tag and immutable source SHA. If an earlier audit exists, compare its SHA with the candidate revision before carrying findings forward.
2. Fetch relevant source at that SHA, preferably batching independent reads: authentication/scopes, authenticated transport, credential persistence, optional integrations, update checks, and helper execution.
3. Trace executable call sites rather than treating README privacy statements or comments as proof. Cite immutable source links for material findings.

## 2. Separate authorization from actual use

1. Extract the exact OAuth scopes and explain read versus modification privileges in plain language. Check separate identity scopes explicitly rather than inferring email access from generic profile access.
2. Trace authorization URL, redirect listener, code exchange, refresh endpoint, and token persistence. A browser login avoids in-app password entry but still grants powerful reusable credentials.
3. Inspect whether authorization codes return to loopback or a remote callback. A public/shared OAuth client ID alone does not demonstrate that its registrant receives tokens; establish the actual redirect and exchange path.
4. Distinguish separate grants for metadata/API access, optional personal application access, and media playback. Successful authorization for one does not prove another works.

## 3. Build a destination-to-payload inventory

For each feature, record destination, trigger/default state, payload fields, authentication attached, and user control. Trace feature guards before calling a disclosure optional or automatic.

- Primary service: account/profile, library, history, control and modification requests. Follow bearer-token transport and any absolute-URL/pagination handling to check destination trust boundaries.
- Alternate content providers: title/artist search terms, media identifiers and stream requests. Verify which request headers and tokens reach them instead of assuming primary-service credentials are reused or isolated.
- Lyrics and enrichment: song, artist, album, duration or other lookup fields. Establish whether lookups run only with a panel open or also in the background.
- Social presence: title, artist, artwork/link and timestamps sent through local IPC can still be published remotely by the receiving application.
- Updates: endpoint, user-agent/version, cadence and disable control. Distinguish release metadata checks from analytics and executable downloads.
- Local receivers: account identifiers and reusable credentials sent during provisioning. Encryption to a receiver-supplied key does not hide the credential from that receiver; identify the user-selection gate.
- Helpers: inspect command arguments, configuration loading, browser-cookie access and inherited environment before making privacy claims about external processes.

Explain that a provider can ordinarily observe the connection's source IP, possibly a proxy/VPN exit, and that repeated song lookups can reveal listening habits without a full-library upload. Do not imply an IP necessarily identifies the Spotify account.

## 4. Check local credential exposure

Trace application and dependency write implementations, parent directory traversal, umask, existing-file modes and OS credential-store use. Use dummy-data isolated probes for uncertain permission behavior; never test with real account tokens. Separate local-file exposure from outbound exfiltration.

For Rust source-build and dependency probes, use [Rust pre-install audit](rust-preinstall-audit.md).

## 5. Report the boundary, not a blanket verdict

Lead with the direct answer about developer collection, then list feature-specific third-party disclosures and credential sharing. State defaults only when checked in code and identify privacy controls that actually exist; do not invent a lyrics or telemetry toggle.

Good: 'No developer collection endpoint was found in the inspected paths; alternate playback and lyric lookup disclose track metadata to their providers. This was source inspection, not traffic capture.'

Bad: 'Your data never leaves Spotify because there is no telemetry.'

Offer focused traffic verification as a separate task if needed, using an isolated profile without exposing tokens. Do not label absent traffic from one feature or one run as proof that the application never transmits other data.
