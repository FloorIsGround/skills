# REA integration and backend selection

Use this for morluto/rea (`rea-agents` on npm), not similarly named repositories. Keep installation approval separate from research or an expression of interest.

## Discover before installing

- Verify the exact npm release with `npm view rea-agents@<version> version engines dist.integrity dist.tarball --json` and compare the consuming runtime's Node version. A newer Node major can still be below the package's required patch/minor floor.
- Read documentation at the release tag, not only `main`. REA tags use `rea-agents-<version>`. Read `docs/installation.md`, `docs/client-configuration.md`, and the selected provider's guide.
- Inventory executable paths and distribution package candidates without installing. PATH absence is not proof that an unpacked Ghidra tree exists nowhere.
- Prefer one stable, version-pinned package installation with absolute runtime/entrypoint paths in each harness. Avoid resolving `@latest` on every launch or depending on a disposable npm cache. Independent stdio clients have independent REA processes and analysis state, not one shared mutable session.

## REA 6.8.0 compatibility

- Node engine: `^22.23.4 || ^24.22.1 || >=26.12.1`. Do not admit Node 26.7 merely because it is 26.x.
- Ghidra adapter accepts **12.1.x** and documents real verification with **12.1.4 + full JDK 21**. Do not automatically install the latest Ghidra: 12.2 is outside this documented adapter range and requires JDK 25.
- Verify Ghidra's own `Ghidra/application.properties` and host-native decompiler. A Java runtime alone is insufficient: the full JDK must provide `javac`.
- Configure `GHIDRA_INSTALL_DIR` and, when needed, `JAVA_HOME` explicitly. REA uses its own headless bridge; the separate LaurieWired GhidraMCP extension is not a prerequisite.
- Ghidra is free/open-source, Apache-2.0. Pin the official release and preserve its upstream notices; commercial IDA/Hopper licenses are unnecessary for this backend choice.

## Packet capture backends

- Supply TShark 4.x and capinfos; field extraction also requires Linux util-linux `prlimit`. `ps` from procps is required for owned Ghidra process launches.
- Pin executable selections with `REA_TSHARK_COMMAND`, `REA_CAPINFOS_COMMAND`, and optionally `REA_TSHARK_PRLIMIT_COMMAND`; use absolute paths.
- REA inspects existing captures. This does not require root, live capture privileges, or adding the user to the wireshark group. Do not enable live capture merely to configure offline analysis.
- The 6.8.0 `inspect_packet_capture` path has a **32 MiB input limit**, bounded field output, and a 30-second command limit. Its separate pcap-summary path uses a **2 GiB snapshot disk budget** and different output/deadline bounds. Do not conflate the two or claim arbitrary large telecom captures are supported by selected-field inspection.
- Narrow or split large captures with preserved source identity/coverage before the bounded field workflow; retain raw-frame/dpkt analysis for exact parsing and bulk workloads. Do not silently represent a filtered subset as a complete capture.
- Existing system dissectors, plugins, and libraries remain trusted. REA process limits/private copies are not an OS sandbox.

## Cross-harness registration and verification

- Upstream setup documents Hermes, Codex, Claude Code, and OpenCode, plus matching workflow skills. Preview exact destinations before any write. For Hermes, use the supported Hermes configuration/connection tools rather than letting upstream setup hand-edit config.yaml; obey the active profile boundary.
- T3 injects its own MCP endpoint through provider-specific adapters. That does not prove arbitrary third-party MCP forwarding or inheritance. Check each provider's effective HOME/config/environment and verify standalone and T3 discovery independently.
- Review the bundled workflow before distributing it into active skill roots. Preserve local orchestration, permissions, and privacy policy.
- Acceptance requires real tool discovery and harmless fixture analysis from each claimed consumer, not merely `rea doctor` in a terminal. Use a known local test binary and a synthetic capture rather than private production artifacts as setup smoke tests. Record configured, discovered, and real-operation-verified states separately.

## Repeatable local backend verification

Resolve the installed launcher and manifests before acquiring another copy. The local deployment uses `~/.local/bin/rea` and `~/.local/share/rea-toolchain`; treat its manifests and live server identity as the installed-version evidence, not a historical version statement in a skill.

```sh
rea doctor --provider ghidra --json
uv run --no-project --with 'mcp<2' ~/.local/share/rea-toolchain/verify_backend.py
```

The existing verifier exercises version/session identity, capture-tool readiness, capture metadata and fields, then Ghidra open/search/pseudocode/close against setup-owned fixtures. It writes operation results under the toolchain's `verification/` directory. This direct backend test does not establish access from a model client; use the acceptance matrix in SKILL.md for those surfaces.

- Assert packet observations through `structuredContent.normalized_result.packets`, including expected frame count, query and A answer; do not search serialized output for a string that may occur in metadata.
- Assert the expected arithmetic expression in the returned pseudocode, then compare the fixture's pre/post digest; a bare digit or plus sign anywhere in the response is insufficient.
- Keep full operation JSON on disk and print compact per-operation status. Project large `binary_session` responses to identity and selected-backend readiness so catalog output does not trigger avoidable context spills or fallback file reads.
- Retain a verifier in a durable toolchain location before advertising a repeatable command; scratch cleanup must not remove the documented acceptance path.
- Report the actual parser build and security-update ownership. A user-local extracted dependency bundle is not an automatic update channel, and a successful static fixture test does not establish safety on hostile inputs.

## Published-release and client pitfalls

- Verify filtering in the installed release before relying on a feature described on `main`. In particular, setting a variable such as `REA_MCP_TOOL_FAMILIES` is not evidence of restriction: enumerate the effective consumer catalog and compare it with the intended allowlist. Use verified host tool filtering and explicit approvals when appropriate.
- REA 6.8.0 advertises even offline capture reads with `readOnlyHint: false`. Untrusted Hermes servers and Codex `-a never` therefore block those calls. Preserve the gate, ask for explicit server-specific trust or normal exact-call approval, and do not retry a denied operation through an alternate transport. A curated Hermes `tools.include` subset and disabled sampling can make an explicitly approved static workflow usable without enabling runtime tools.
- Native CLI config writers can normalize unrelated defaults, such as deleting an explicit empty Codex `args` array. Back up privately and compare parsed unrelated configuration after registration; restore unintended changes. Claude can independently refresh unrelated feature caches during normal CLI startup, so distinguish cache refresh from changed permissions or MCP definitions.
- For OpenCode V2, native `mcp add` writes `mcp.servers.<name>`, not the V1 `mcp.<name>` shape. A fresh `mcp list` can return an empty runtime list before the config plugin/catalog initializes even when `debug config` sees the definition. Verify a real session and Code Mode `tools.<server>.<tool>` operation before concluding inheritance failed. Keep Code Mode results projected to necessary fields; oversized identity/catalog dumps can cause avoidable fallback file reads.
- REA's doctor recognizes its own expected launcher/skill identity and can label a working pinned custom wrapper registration as stale. Use scoped `rea doctor --provider ghidra --json`, actual `binary_session` identity and backend calls together. Do not overwrite safe curated configurations merely to remove unrelated informational warnings.
- When desktop administrative authorization is unavailable and no denial forbids the work, cancel the still-waiting authorization process before choosing a no-root installation. Download exact dependency candidates through the system package manager, extract under a private sysroot, and verify Java/javac, shared libraries and actual dissections. A TShark wrapper can set scoped `LD_LIBRARY_PATH`, `WIRESHARK_DATA_DIR` and `WIRESHARK_PLUGIN_DIR`; select it with absolute REA command overrides. This is a private dependency bundle, not a system-package installation, auto-updated security feed or sandbox. Record source versions/hashes and do not represent an older distro Wireshark build as the newest upstream release.

Sources: https://github.com/morluto/rea ; https://registry.npmjs.org/rea-agents ; release-tag docs under `https://github.com/morluto/rea/tree/rea-agents-6.8.0/docs` ; https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build
