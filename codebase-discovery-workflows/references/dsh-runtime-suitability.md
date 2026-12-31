# DeepSeek Harness suitability audits

Use when deciding whether DeepSeek Harness (dsh) should host a domain-specific agent application.

## Audit method

- Resolve the upstream repository first: https://github.com/deepseek-ai/deepseek-harness. Read architecture, safety notice, SDK documentation, and actual profile bundle YAML before crediting modularity.
- Separate agent-runtime reuse from domain-engine reuse. Replaceable model adapters, tools, prompts, loops, and session persistence do not supply application scheduling, cross-agent transactions, access-controlled world truth, or human role ownership.
- Inspect the explicit `packages/bundle/sdk-minimal/cordis.patch.yml`, not just its name. The inspected tree included persistent shell tools and `sandbox-policy.mode: danger-full-access`. A minimal SDK composition is not a minimal-authority composition. Recommend a reviewed custom profile exposing only domain APIs, not arbitrary shell/filesystem access.
- Check HMR defaults for the chosen carrier. Architecture and HMR references describe SDK/headless/ACP disabling HMR by default. Source/config replacement is not a durable-state migration or guarantee of uninterrupted active jobs. Prefer controlled reload boundaries for simulation rule changes and pin versions for comparable evaluations.
- Read `packages/preset/agent-preset-registry/src/mount.ts` for actual scoped service enforcement. Cordis isolation realms are registration scoping, not OS security or application data authorization.
- Treat Python SDK as a subprocess JSON-RPC client driving a Node/Cordis composition. Native custom plugins are TypeScript/JavaScript; Python SDK availability does not establish Python-native plugin support.
- Keep conversation logs separate from authoritative domain event logs. Resuming/forking a session does not roll back external tools or reproduce a multi-agent world's state.
- State verification level precisely: source inspection supports an architectural recommendation, not a claim that a custom stripped profile boots or enforces isolation. Prove boot, restricted tool roster, adversarial access checks, duplicate-delivery idempotency, and restart recovery in a later authorized spike.

## Useful primary source paths

- `docs/architecture.md`: profiles, bundles, scoped tools, SDK, session semantics.
- `python/sdk/README.md`: explicit home, profile patches, provider routes, subprocess lifecycle.
- `packages/bundle/sdk-minimal/cordis.patch.yml`: actual mounted services and shell defaults.
- `packages/boot/hmr/README.md`: defaults, reload behavior, limitations.
- `SAFETY.md`: developer-preview status and isolation limitations.

These interfaces are preview-version-sensitive. Re-read current sources before implementation rather than treating these paths as a stable API contract.
