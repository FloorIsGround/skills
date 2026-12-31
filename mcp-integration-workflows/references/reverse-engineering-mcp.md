# Reverse-engineering MCP integrations

Use this reference to select and evaluate a reverse-engineering tool bridge, then configure approved clients. These are upstream-documented discovery and setup steps, not a claim that REA or any backend is installed or exercised locally.

## 1. Resolve the project and target

- Identify the exact repository before evaluating a short name. For REA, the project discussed here is https://github.com/morluto/rea and the npm package is `rea-agents`. GhidraMCP has multiple implementations; https://github.com/LaurieWired/GhidraMCP is one community implementation, not an official NSA AI feature.
- If general web search returns no results, query GitHub repository search directly with focused terms, inspect `full_name` and `description`, then fetch the candidate's raw README. Empty search results do not establish that a project is absent.
- Distinguish a tool bridge from the analysis engine and the agent: Ghidra provides disassembly/decompilation; GhidraMCP exposes Ghidra operations; REA supplies broader CLI/MCP workflows and can use Ghidra or other native engines. The consuming agent interprets the results.
- Select by artifact and question. Prefer a focused Ghidra bridge for an existing Ghidra investigation, and evaluate REA for investigations spanning native code, application packages and runtime observations. Start ordinary Java JAR inspection with a Java decompiler such as Vineflower or CFR; do not infer general JAR support from REA's Android/JADX integration.

## 2. Check source and prerequisites before acquiring software

Read the selected revision's README, `package.json`, installation guide and client-specific configuration guide:

- https://github.com/morluto/rea/blob/main/docs/installation.md
- https://github.com/morluto/rea/blob/main/docs/client-configuration.md
- https://github.com/morluto/rea/blob/main/docs/native-investigation.md
- https://github.com/morluto/rea/blob/main/docs/mcp-contracts.md

For REA, inspect current package metadata with `npm view rea-agents version engines bin repository --json` and compare the supported runtime with `node --version`. Do not freeze a Node minimum or package version from an earlier explanation. Verify exact installed commands with `rea --help` and `rea setup --help` after approved acquisition. Review package scripts and dependencies before installation; reading metadata is not approval to execute package code.

Check prerequisites for the selected workflow only. Native decompilation needs a supported installed engine; static application inspection does not necessarily need one. Ghidra provider readiness is separate from REA MCP readiness. Do not automatically install commercial engines, activate trials or acquire every optional dependency.

## 3. Preview the approved client scope

REA documents the following setup preview for the four clients; confirm client IDs against the selected version's help before using it:

```bash
rea setup --client hermes --client codex --client claude_code --client opencode --dry-run
```

Inspect the proposed runtime/script paths, active Hermes home, provider settings, backups and skill destinations. The preview is not installation acceptance. Keep Hermes configuration changes on Hermes-supported management paths rather than letting a generic setup tool rewrite its YAML without the required review.

For repeated multi-client use, consider a reviewed version-pinned package with stable absolute runtime and entrypoint paths. Avoid `@latest` acquisition on every MCP startup. A package-runner registration can depend on its cache; installing a separate global copy does not update old registrations. Keep the current working directory meaningful for relative target paths.

Install matching workflow instructions as well as the MCP registration when approved. Check existing shared-skill distribution before writing additional copies, and preserve local policy rather than blindly replacing it with upstream instructions.

## 4. Accept each surface with real evidence

Use the cross-harness rules in SKILL.md and the T3 reference. Normal independent stdio launches can share an installed package while retaining separate processes and analysis state; do not present them as one common Ghidra database.

1. Discover the expected tools from the actual consuming client.
2. Use a known disposable artifact and one harmless operation. REA documents `binary_session` for session identity; verify its current schema instead of guessing arguments.
3. Exercise the selected backend. For authorized native CLI diagnostics, `rea inspect /absolute/path/to/known-program --provider ghidra --json` tests that CLI/provider path, not MCP visibility in another client.
4. Confirm artifact identity, operation result and coverage/limitations. Preserve evidence IDs and exact function addresses where available; distinguish unavailable analysis from observed absence.
5. Report package present, registration saved, tools visible and backend analysis passed separately. Repeat through each requested T3 provider only when that smoke is authorized.

## 5. Keep analysis boundaries explicit

- Start with static inspection when it answers the question; target execution and instrumentation have different effects and permissions. Local execution is not a sandbox.
- Treat decompiler output and agent explanations as hypotheses to check against assembly, related functions or controlled runtime evidence. They do not recover the exact original source.
- Explain that local analysis can still disclose returned code and data to the agent's model provider. Keep private artifacts and tool chaining within the approved scope.
- Label README/source review as documented capability, not a hands-on reliability verdict. Broad format coverage is not evidence of better analysis for a particular binary.
