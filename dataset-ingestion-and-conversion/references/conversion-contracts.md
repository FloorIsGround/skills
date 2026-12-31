# Canonical Conversion, Identity & Release Contracts

Reference for `dataset-ingestion-and-conversion`. Preserves strict source identity, label mapping, dataset-independent grouping, source semantics, round-trip testing, licensing, and reviewed Hub release rules.

## 1. Triage & Content-Verified Identity
- Resolve the exact upstream release (ask for a URL/path if ambiguous), inspect actual archive members and literal schemas (not guesses), and classify each candidate (`train`, `held-out transfer`, `auxiliary`, or `unsuitable`).
- Hash actual input bytes and fail closed unless the hash matches a reviewed canonical input or explicit derived receipt (binding current hash, source variant, canonical parent hash, derivation policy/version, and review status).
- Verify against canonical releases by row count, per-row text equality in order, and exact value equality — reporting the first mismatch with both sides. Do not trust filenames or platform `id` columns as semantic identity.
- Compute the full mapping between differing categorical columns: if it is a bijection, record "verified with documented relabeling" and encode the mapping explicitly in code.

## 2. Explicit Label Semantics in Code
- **Never pass source integer labels through.** Decode to semantic names via an independent table for the file's actual convention, then re-encode via an independent target table; unit-test the pass-through failure directly.
- Refuse out-of-range or missing labels rather than mapping them to a class; drop non-consensus rows explicitly with counts reported.
- Label probabilistic target semantics explicitly (`exact synthetic posterior`, `human subjective probability`, `class-vote distribution`, `hard label`, `teacher distribution`) — never conflate them.

## 3. Dataset-Independent Group Identity & Source Semantics
- Key splits on the underlying example **alone**, never `(dataset, group)`. Carry parent identity explicitly on derived records (never fabricate it by rewriting a child hash prefix). Report record counts alongside unique group counts.
- Preserve exact original bytes/hashes separately from parsed outputs (disable Git CRLF normalization on byte fixtures). Carry timestamp kind/units/clock alignment, frame/pose/quaternion conventions, and unknown/null validity flags explicitly without fabricating missing sensor metadata. Keep raw vs. postprocessed streams in distinct evaluation contexts.

## 4. Round-Trip Golden Fixtures & Licensing
- Assert exact round-trip fidelity (`decode -> normalize -> serialize -> parse`) on target vectors, semantics, option IDs, state, question, group ID, task family, and conversion version — use exact equality (documenting any 1-ULP binary float complement rather than loosening tolerances). Include real golden rows per class and bump conversion version whenever wording, serialization, or candidate construction changes.
- Record **both** dataset license and upstream source licenses (e.g., caption/image/repo terms); resolve separate code-vs-data licenses before ingesting. Treat restricted access as a stop, not a prompt to hunt for mirrors.

## 5. Reviewed Dataset Release
1. Locate actual release bundles, manifests, and review receipts before summarizing publication status.
2. Freeze destination repo, file allowlist, SHA-256 hashes, counts, exclusions, and visibility; never invent a blanket license from model tags.
3. Keep private review staging (`private=True`), public release, and benchmark-page updates as separate authorized actions.
4. Authenticate as the intended account, inspect the target repo, and refuse unexpected existing content/visibility instead of overwriting. Use an approved `uv run` Python environment.
5. Upload **only** the hash-verified allowlist in a commit bound to the observed parent SHA (never upload whole task directories containing credentials, logs, or excluded rows).
6. Read back repo visibility, commit SHA, and file inventory; re-download every file at the returned commit, compare SHA-256, and confirm anonymous access fails for private repos (`references/hub-release-verification.md`).
