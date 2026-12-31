# Rust desktop pre-install audits

## Bound the claim

- Freeze the source commit and recheck main/tag before reporting. Inspect runtime, build.rs, helper-vendoring scripts, installers and update mechanisms before invoking Cargo builds. Source builds execute dependency build scripts and proc macros too.
- Distinguish malicious intent, exploitable defects, intentional trust boundaries, maintenance advisories, source build success, live feature testing and release-binary equivalence. One successful build is not a reproducible-build proof.

## Isolated build verification

- Prepare a trusted Dockerfile in a dedicated small context, never a context containing downloaded Cargo caches or build output. Install OS build dependencies and the exact rust-toolchain.toml version there. A rust:<major.minor> image can contain a newer patch than the repository pin; inspect `rustup toolchain list`, explicitly install the pin, and set RUSTUP_TOOLCHAIN.
- Mount source read-only and a dedicated audit work directory writable. Do not mount host home, credentials, SSH agent, Docker socket, display or audio/session sockets. Run with matching non-root UID, cap-drop ALL, no-new-privileges, read-only root, resource limits and a work-local TMPDIR. Root with capabilities dropped cannot necessarily write a host user-owned bind mount.
- Run `cargo fetch --locked --target <triple>` in a networked preparation container, then `cargo build --frozen --release --target <triple>` in a network-none container. Cargo fetch does not build the project. Inspect any missing dependency blocker rather than allowing build-time downloads.
- For a version-only smoke test, run the built binary inside that same restricted container. Never claim GUI/login/playback success from `--version`. Never install during a pre-install audit.
- State whether optional bundled executables were omitted. A Rust application embedding a downloaded prebuilt helper is not an entirely-from-source toolchain; check pinned hashes independently against the helper's upstream release.

## Updating a previously reviewed desktop app

- Pin the new release tag and inspect the full delta from the installed release before building. Use an isolated checkout; confirm the user's working checkout is clean before updating it. Reuse the trusted build image and mount registry caches read-only, never the Cargo home containing credentials.
- Keep the old application running during compilation. Build and run focused changed-component tests offline, then smoke-test the version in the restricted container before replacing the live executable. Report focused tests as focused tests, not a full suite.
- Capture current playback metadata/state before a graceful application-specific quit. Keep a private, durable rollback directory containing the old binary, package-manager records, config and state; snapshot mutable settings after the app exits. Do not print stored OAuth credentials.
- Replace the binary atomically, keep the existing secure launcher, and align only the application's Cargo install record and reviewed clean source checkout when it was installed through Cargo. Preserve other installed-package records.
- Relaunch normally, verify the exact running executable/version and mapped window, and compare configuration fields with the backup without exposing client IDs or tokens. If restoring playback, send one restore action after account initialization; do not hammer throttled APIs. After a seek, allow position state to settle before comparing two later samples: a single jump from zero to the seek target does not prove continued playback. Check an active, unmuted audio stream separately.

## Dependency advisory triage

- Parse Cargo.lock with trusted TOML tooling and query exact crate/version tuples, batching OSV querybatch calls. Save full responses. A single issue may have both RustSec and GHSA IDs; package entries and vulnerabilities are different counts.
- Resolve the selected target's active normal/build dependency graph with `cargo tree --frozen --target <triple> -e normal,build`. Use version-qualified `-i name@version` when duplicate crate versions exist. Lockfile-only optional/other-target packages are not evidence of runtime exposure.
- Parse tree identifiers with whitespace-bounded patterns such as `^(\S+) v(\S+)`; `[^ ]` matches newlines and silently corrupts joins.
- Inspect feature enablement and caller paths. Brotli/CRL/custom-session-store/namespace-parser advisories often have precise prerequisites. Explain non-reachability and uncertainty rather than asserting every database hit is exploitable.
- Inspect dependency implementations for sensitive persistence. Application-owned token files can be 0600 while a playback library writes reusable credentials with default 0666/umask modes. Consider ancestor-directory traversal, umask and existing-file permissions.

## Focused probes

- Prove file-permission behavior with dummy data in an offline container, not real tokens. A small audit-owned Rust program can link existing exact dependency rlibs without changing the source checkout.
- Direct rustc linking may need both target release/deps and host release/deps search paths for proc-macro dependencies. Match the built library's panic strategy (`-C panic=abort` for abort-profile libraries), compiler and target.
- Trace helper selection before recommending mitigations: an explicit configured binary or a bundled helper may still cause every PATH candidate to execute `--version`. An explicit path is not a complete mitigation if enumeration continues.
- Treat LAN receiver provisioning as a credential-sharing trust boundary. Encryption to a receiver-supplied key does not protect the credential from that receiver; establish whether user selection is required.
