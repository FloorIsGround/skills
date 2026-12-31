---
name: critical-infrastructure-ai-assurance
description: Evaluate hosted AI/model providers and application architectures for telecom, OT, utilities, transport, healthcare infrastructure, and other high-consequence environments. Produces integrity-first evidence notes, provider comparisons, due-diligence questions, and bounded deployment recommendations.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [research, security, ai-assurance, critical-infrastructure, telecom, vendor-risk, data-integrity]
    related_skills: [research-and-monitoring-workflows, paper-claim-audit]
---

# Critical-Infrastructure AI Assurance

## Use this skill when

- Assessing OpenAI, Anthropic, Google, Azure, AWS, model gateways, aggregators, or smaller inference providers for critical/high-consequence use.
- Reviewing AI for telecom, operational technology, utilities, transport, emergency services, healthcare infrastructure, or regulated control environments.
- The user asks about provider security, trust, compliance, model risk, procurement readiness, or safe deployment boundaries.
- Data integrity, operational safety, forensic accountability, or autonomous action matters more than generic benchmark performance.

## Core distinction

Evaluate three layers separately:

1. **Provider assurance:** Can the service operator protect and operate the platform? Evidence includes contracts, audits, certifications, identity, incident response, subprocessors, and resilience.
2. **Model assurance:** Is the exact model/build evaluated, versioned, documented, and constrained?
3. **Application safety case:** Can the specific workflow tolerate model errors, refusals, drift, partial responses, prompt injection, route substitution, and outage?

A provider can have excellent SOC/ISO coverage while model output remains unsuitable for autonomous control. Never use security certification as evidence of semantic correctness.

## Default critical-infrastructure boundary

Treat the model as an **untrusted advisory component** unless a separately approved safety case proves otherwise:

- no production write credentials;
- authoritative source data remains outside the model;
- deterministic parsing and validation;
- independent evidence checking;
- explicit completion/refusal/truncation handling;
- per-user/workload identity;
- immutable local audit records;
- human dual approval for consequential actions;
- fail-closed behavior and tested manual fallback.

## Evidence grades

- **A — independently auditable:** government/standards publication, third-party audit/certificate actually inspected, or signed contractual control.
- **B — first-party documented:** provider contract, DPA, security schedule, technical docs, model/system card, or status page.
- **C — observed:** dated passive inspection of public TLS, headers, API metadata, status, or page content.
- **D — not publicly evidenced:** artifact searched for but not found. This is a due-diligence gap, not proof the control is absent.

Do not label certification marketing as “strong audit evidence” if the underlying report, exceptions, scope, and Statement of Applicability were not inspected.

## Workflow

### 1. Define consequential scope

List:

- authoritative systems and datasets;
- actions that could alter routing, charging, provisioning, safety, security policy, subscriber state, or physical process;
- maximum tolerated error/outage;
- whether the model is advisory, approval-supporting, or actuating;
- retention/classification constraints;
- required manual fallback.

### 2. Establish an authoritative baseline

Prefer CISA, NSA, NIST, DHS, NCSC/ACSC, sector regulators, and standards bodies. Extract requirements for:

- governance and accountable owners;
- provenance, authoritative data, hashes/signatures, and anti-poisoning controls;
- secure procurement and supply-chain transparency;
- identity, least privilege, segmentation, logging, and monitoring;
- realistic testing/evaluation, drift, versioning, change notice, canary, and rollback;
- human oversight, override, failsafe operation, and manual procedures;
- incident response, evidence preservation, RTO/RPO, and provider exit.

### 3. Research each provider across five surfaces

1. **Trust/security:** certifications, audit reports, encryption, key management, vulnerability disclosure, incident response.
2. **Contract/privacy:** legal entity, governing law/forum, DPA, security schedule, breach notice, liability, indemnity, retention/training, deletion, subprocessors.
3. **Technical control plane:** SSO/MFA/SCIM/RBAC, workload identity, IP/mTLS/private connectivity, audit logs, regions, admin APIs.
4. **Model governance:** system/model cards, threat models, red-team results, intended use, exact build/snapshot, deprecation/change policy, structured-output limitations.
5. **Operations:** status history, component/model scope, SLA/SLO, RTO/RPO, support escalation, failover behavior.

### 4. Check public consistency non-invasively

Unless the user authorizes more, limit observations to:

- TLS/certificate and common response headers;
- RFC 9116 `/.well-known/security.txt`;
- public `/v1/models` or model catalog;
- homepage, pricing page, docs, and API catalog for the same model;
- status pages via a real browser when JavaScript-rendered.

Cross-page consistency is an integrity signal. Compare exact model ID, owner, quantization, context, price, speed, and release/build. Record conflicts precisely and say that a public inconsistency does **not** prove inference or billing is wrong.

For dynamic pages, use `browser_navigate` and an IIFE in `browser_console`:

```js
(() => {
  const text = document.body.innerText;
  const i = text.toLowerCase().indexOf('model-id');
  return i < 0 ? 'not found' : text.slice(i, i + 800);
})()
```

### 5. Treat ZDR as a scoped confidentiality control

Zero Data Retention does not establish data integrity and can reduce provider-side forensic reconstruction. Determine separately:

- transient memory, swap, CDN/WAF, cache, moderation, crash dump, billing, telemetry, and backups;
- endpoint/feature exceptions;
- every upstream processor and route;
- whether signed provenance receipts are available without provider content retention.

Require customer-side tamper-evident records of source hashes, user/workload identity, request/response hashes, actual provider/route/model/build/quantization/region, completion state, validators, approvals, and downstream actions.

### 6. Compare availability fairly

Do not visually compare uptime percentages without warning when vendors use different windows, components, regions, tiers, error definitions, or monitoring platforms. Status pages are transparency evidence, not an SLA. Record the visible scope and timestamp; never annualize an unknown window.

### 7. Write evidence notes before conclusions

Recommended artifact set:

```text
00-scope-and-method.md
01-sector-integrity-baseline.md
02-provider-a-findings.md
03-provider-b-findings.md
04-comparison-matrix.md
05-due-diligence-questionnaire.md
06-sources.md
07-verification-notes.md
REPORT.md
README.md
evidence/YYYY-MM-DD-passive-observations.md
```

Each conclusion should be traceable to a verified control, first-party claim, passive observation, evidence gap, or customer-owned control.

For a reusable control matrix, provider questionnaire topics, and final-report outline, read `references/provider-audit-protocol.md`.

### 8. Adversarially review and verify

Before finalizing:

- independently re-fetch decisive claims;
- have an adversarial reviewer search for overclaims, unfair framing, inconsistent numbers, and missing integrity controls;
- verify all local Markdown references and table columns;
- check source URLs while treating anti-bot 403/timeouts as transport limitations when another grounded extraction already succeeded;
- remove invalid downloads rather than presenting them as evidence;
- record accepted corrections and remaining limitations.

## Common pitfalls

1. **Conflating platform security with output truth.** SOC 2/ISO do not validate model answers.
2. **Treating “not found” as “does not exist.”** Say “not publicly evidenced” and create a vendor question.
3. **Equating ZDR claims.** Distinguish audited/contractual/configurable controls from first-party policy statements.
4. **Comparing status percentages directly.** Scope and window may differ.
5. **Overstating legal conclusions.** Flag ambiguity for counsel; do not declare a clause void or unenforceable.
6. **Trusting one provider page.** Compare homepage, pricing, docs, catalog/API, status, and contract surfaces.
7. **Logging too little under ZDR.** Preserve local integrity evidence without unnecessarily retaining sensitive content.
8. **Using schema compliance as factual validation.** Structured output guarantees shape, not semantic correctness.
9. **Allowing model-held production credentials.** Separate drafting from actuation using deterministic policy and approval.
10. **Stopping at notes.** Deliver a decision report, due-diligence package, and verification record.

## Decision language

Prefer bounded conclusions:

- “Advance to enterprise due diligence and a controlled advisory pilot.”
- “Isolated, non-sensitive evaluation only pending specified evidence.”
- “Not approved for autonomous production control.”

Avoid unqualified statements such as “secure,” “safe,” or “untrustworthy.”

## Verification checklist

- [ ] Consequential scope and prohibited actions defined.
- [ ] Authoritative baseline sources captured.
- [ ] Provider, model, and application assurance separated.
- [ ] Legal entity, contracts, audits, and subprocessors checked.
- [ ] Model/build/route provenance checked.
- [ ] ZDR exceptions and forensic implications documented.
- [ ] Status metrics scoped and not unfairly compared.
- [ ] Cross-page catalog consistency checked.
- [ ] Advisory/actuation boundary explicit.
- [ ] Claims cited and evidence grades retained.
- [ ] Adversarial review completed.
- [ ] Local artifacts and references verified.
