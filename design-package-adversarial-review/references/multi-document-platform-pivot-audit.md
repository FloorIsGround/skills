# Multi-document platform pivot audit

Use this reference when a design package spans authentication, tenancy, billing, ledgers, serverless infrastructure, and a separate frontend/BFF.

## Build a contract matrix before trusting prose

Extract each governing contract from every document and diff it across files:

| Contract | Questions that must have one answer |
|---|---|
| Billing owner | user, workspace, organization, or billing account? |
| Provider customer key | which immutable internal ID becomes `external_customer_id`? |
| Wallet | who owns balance and reservations? |
| Attribution | where are actor, project, API key, request, and session recorded? |
| Session API | exact route namespace, scopes, ownership, and inference binding? |
| Entitlement | identity proof, commercial grant, and promotional eligibility separate? |
| BFF trust | forwarded user token or service identity asserting an actor? |
| Webhook result | handled, ignored, quarantined, failed, and retry behavior? |

Search every document for old synonyms and obsolete route/scope names after patching. A clean Markdown/link check does not detect semantic contradictions.

## Provider-surface asymmetry

When vendor docs expose similar controls under different names in create/API and update/CLI surfaces, do not normalize them by assumption. Model each field separately, cite the surface, set dangerous defaults explicitly, and require raw read-back before declaring the policy applied. For autoscaling/serverless systems, specifically verify loaded-worker floor, cold-worker floor, max workers, inactivity behavior, and endpoint state. Defaults that imply paid workers are a high-severity finding.

## Identity, tenancy, and billing separation

Keep these distinct in the audit:

- actor identity (`user_id`, IdP subject);
- resource boundary (`workspace_id`, `project_id`);
- commercial owner (`billing_account_id`);
- provider IDs (customer/subscription/order mappings).

A provider customer tied to the acting user conflicts with organization billing. A user-owned wallet conflicts with pooled workspace billing. A user-scoped session route conflicts with workspace/project authorization. Find and rank these as one bug class, not isolated wording issues.

## BFF split-brain checks

A frontend BFF may compose responses and retain disposable UI state, but must not calculate balances, grant entitlements, authorize from cached membership, or control cloud resources directly. Require:

- user-scoped routes authenticate the forwarded end-user token;
- M2M credentials only for operations with no acting user;
- cache keys include actor, workspace, and authorization generation;
- membership removal/workspace switch invalidates or bypasses old cache entries;
- browser data-plane tokens are short-lived, memory-only, narrowly scoped, and project/session-bound.

## Webhook acknowledgement semantics

Verify raw-body signature checking, unique provider-event persistence, asynchronous normalization, explicit terminal outcomes, and reconciliation. Invalid signatures and transient persistence failures should be retryable/non-2xx. Signature-valid permanent business errors should be durably quarantined/ignored and acknowledged so retries do not disable the endpoint. `processed_at` alone is ambiguous.

## Authentication abuse boundary

Identity-provider bot protection does not protect authenticated compute or promotional balances. Verify both layers:

- hosted auth: email verification, rate limits, bot/brute-force/repeat-signup/domain protections, challenge policy;
- application: API-key/project/workspace/IP rate limits, concurrency, generation caps, logical-session limits, wallet reservations, promotion reuse, and cloud-cost ceilings.

Keep automated browser tests in staging and avoid broad production allowlists.

## Migration gates

When moving from user-owned to tenant-owned billing, require a dual-resolution phase: backfill mappings from every legacy provider-ID location, create personal workspaces/billing accounts, retain legacy external-ID aliases, test provider support for changing external IDs, and preserve webhook/portal/subscription continuity. “Preserve old records” without naming sources and resolution behavior is not an implementation plan.

## Close-out regression probes

After fixes, mechanically search for:

- old external-customer ownership wording;
- old wallet/table names and bucket vocabulary;
- un-namespaced session routes and obsolete scopes;
- stale “current behavior” claims;
- provider parameter names copied between incompatible surfaces;
- planned model/resource slugs absent from the runtime catalog;
- webhook states still represented by one processed flag.

Then rerun Markdown links/fences/whitespace, relevant provider tests, repository tests, and `git diff --check` on the final tree—not the pre-review tree.
