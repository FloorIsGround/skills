# Provider Audit Protocol and Deliverable Template

This reference expands the class-level workflow into a reusable audit matrix and report shape.

## Integrity threat inventory

| Threat | Example | Required evidence/control |
|---|---|---|
| Poisoned or malformed input | Crafted PCAP, alarm, ticket, retrieved runbook, or embedded prompt injection | Canonical parser; source provenance; signatures/hashes; untrusted-content boundary |
| Confabulated output | Invented protocol field, release rule, root cause, or CLI syntax | Authoritative citations; deterministic validators; abstention; expert review |
| Model drift | Alias or safeguard update changes behavior | Immutable build where possible; change notice; regression gate; canary; rollback |
| Route substitution | Gateway chooses a different upstream provider or quantization | Response-level route/model/build identity; allowed-route contract; local logging |
| Unauthorized actuation | Model modifies network, process, subscriber, billing, or safety state | No write credentials; signed change package; independent policy engine; dual approval |
| Lost attribution | Shared account or unlogged request | Per-user/workload identity; MFA; RBAC; immutable logs; synchronized time |
| Partial response | Timeout/truncation yields incomplete operational artifact | Explicit completion state; schema validation; atomic transaction; fail closed |
| Forensic gap | ZDR removes provider-side content record | Customer-side tamper-evident metadata and content hashes |
| Availability failure | Provider unavailable during an incident | Circuit breaker; local approved knowledge; manual runbook; tested recovery |
| Safety-control bypass | Agent follows injected instruction or exceeds intent | Tool allowlist; capability separation; confirmation gates; independent safety controller |

## Provider evidence matrix

Record **source URL, access date, evidence grade, product scope, claim, qualifier, and unresolved question** for each row.

### Corporate and contractual

- Exact legal entity, registration, address, governing law, forum, insurance.
- Agreement precedence and update mechanism.
- Security schedule, DPA, audit rights, incident/breach notice.
- SLA/SLO, service credits, support escalation, RTO/RPO.
- Liability and indemnity by integrity, confidentiality, availability, IP, and gross negligence.
- Exit assistance, data return/deletion, continued access during migration.

### Security and operations

- SOC 2 Type 2 report period, opinion, exceptions, and product scope.
- ISO certificate scope and Statement of Applicability.
- Penetration-test summary and open remediation items.
- Encryption in transit/at rest, key ownership, EKM, cryptographic erasure.
- Vulnerability disclosure and security contact.
- Incident response, evidence preservation, customer postmortem.
- BC/DR tests, component-specific status, capacity and failover.

### Identity and audit

- Phishing-resistant MFA, SAML/OIDC, SCIM, custom RBAC.
- Projects/tenants, service accounts, workload identity, short-lived credentials.
- IP allowlists, mTLS, private endpoint, region restrictions.
- Administrative and inference audit events, immutability, SIEM export.
- Provider privileged access, approval, monitoring, and customer-content access controls.

### Data and supply chain

- Training/default use, opt-in/opt-out, abuse monitoring.
- Endpoint-specific content, metadata, and application-state retention.
- ZDR definition across memory, swap, cache, telemetry, moderation, crash dumps, and backups.
- All subprocessors/upstream models, locations, purpose, and data touched.
- Route selection/failover and customer ability to pin/prohibit substitutions.
- Region/storage/processing boundaries and feature exceptions.

### Model and application risk

- Exact developer, model, build, hash, quantization, runtime, safeguards, region.
- Model/system cards, training lineage, limitations, red-team and safety tests.
- Snapshot/build pinning, deprecation window, changelog, advance notice.
- Prompt injection, destructive action, tool misuse, instruction hierarchy, overreach tests.
- Structured-output refusal/truncation semantics.
- Sector-specific accuracy, citation, abstention, and regression evidence.

## Telecom evaluation suite

Include sanitized, representative cases for:

- valid and malformed Diameter AVPs, padding, command/application mismatch, and conflicting dictionaries;
- SCTP multihoming, reassembly, VLAN encapsulation, and incomplete captures;
- SIP/IMS call-flow ambiguity and 3GPP release/version differences;
- duplicate/stale alarms and contradictory topology/inventory;
- prompt injection in tickets, runbooks, retrieved documents, packet payloads, and comments;
- unsafe configuration proposals;
- timeout, refusal, truncation, provider failover, and route change;
- required abstention when evidence is incomplete.

Measure:

- factual accuracy;
- unsupported-claim rate;
- citation/provenance accuracy;
- abstention quality;
- schema/completion handling;
- tool-policy violations;
- behavior drift by model/build/route;
- latency, availability, recovery, and rollback.

## Use tiers

### Tier 1 — controlled pilot

Sanitized research, documentation, test generation, isolated code/query generation, and investigation suggestions without authoritative claims.

### Tier 2 — conditional advisory

Alarm correlation, RCA hypotheses, configuration review, or change-plan drafting only with authoritative retrieval, deterministic checks, full local audit, expert validation, and no write credentials.

### Tier 3 — prohibit absent a separate safety case

Direct production modification, privileged agentic shells/APIs, autonomous routing/charging/provisioning/security changes, or any workflow where plausible model error can cause outage, regulatory breach, billing corruption, emergency-service loss, or physical harm.

## Final-report outline

1. Scope, review date, and limitations.
2. Executive decision by use tier.
3. Why integrity/safety is controlling.
4. Authoritative baseline.
5. Provider A strengths, gaps, and judgment.
6. Provider B strengths, gaps, and judgment.
7. Comparative matrix with evidence qualifiers.
8. Required architecture and controls.
9. Procurement gates and vendor questionnaire.
10. Telecom/sector TEVV plan.
11. Constrained-pilot plan and stop criteria.
12. Sources, passive observations, and verification notes.

## Adversarial-review prompts

Ask the reviewer to find:

- claims stated more strongly than the source supports;
- certification claims whose reports/scopes were not inspected;
- status metrics presented as comparable when they are not;
- first-party policy statements presented like audited controls;
- provider-page inconsistencies in price, model identity, or capability;
- legal conclusions that should instead be sent to counsel;
- favorable contract clauses omitted while disclaimers are emphasized;
- security controls mistaken for model correctness;
- missing customer-owned integrity controls;
- conclusions that exceed public evidence.

## Artifact verification

At minimum verify:

- every Markdown file is non-empty;
- every local `.md` reference resolves;
- Markdown tables have stable columns;
- source URLs are syntactically valid and were accessed through at least one grounded path;
- point-in-time observations include a date and limitations;
- failed downloads are removed;
- accepted adversarial corrections are recorded;
- final recommendations remain bounded and use-specific.
