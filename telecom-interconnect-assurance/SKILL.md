---
name: telecom-interconnect-assurance
description: Use when investigating telecom interconnect data anomalies.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [telecom, roaming, interconnect, routing, data-integrity, assurance]
    related_skills: [research-and-monitoring-workflows, pcap-protocol-analysis]
---

# Telecom Interconnect Assurance

## Overview

Investigate suspected errors or abuse in telecom interconnect reference data and routing metadata without conflating documentation, configuration, private routing, and public routing. Applies to roaming documents and systems such as IR.21/RAEX, IR.85, GRX/IPX inventories, TADIG associations, prefix/ASN lists, firewall allowlists, and similar partner-exchange data.

Use authoritative standards for field semantics, preserve source URLs and revision dates, and clearly separate direct evidence from inference. When exact network identifiers are confidential, work from relationship, ownership, and control facts rather than pressuring the user to disclose them.

## Core Workflow

1. **Define the anomaly.** Identify which metadata object is wrong: prefix, ASN, owner, TADIG, VLAN, provider, effective date, or route expectation.
2. **Separate evidence layers.** Assess registry ownership, public BGP/RPKI, private interconnect routing, and exchanged reference/configuration metadata independently.
3. **Establish valid exceptions.** Check hosted-network, MVNO, shared-core, MOCN, network-extension, delegated-service, roaming-hub, and named third-party-owner relationships before calling a third-party value erroneous. A bilateral roaming agreement alone does not imply shared address ownership.
4. **Search public sources.** Query legal and commercial operator names, identifiers, relevant standards, incident terms, and dates. Timestamp negative findings; member-only operational incidents may not be publicly indexed.
5. **Read the governing standard.** Verify the exact purpose and downstream use of the field. Do not rely on generic BGP knowledge for a private interconnect schema.
6. **Assess blast radius.** Determine whether the bad data could feed firewalls, border policy, inventory, provisioning, XML/API consumers, or automated partner workflows.
7. **Verify routing separately.** Check public BGP/RPKI and private GRX/IPX-facing RIBs, route-server views, update logs, and provider telemetry. Clean public collectors do not rule out private propagation.
8. **Classify cautiously.** Report data integrity, configuration exposure, private routing impact, public routing impact, and malicious intent as separate dimensions.
9. **Recommend correction and disclosure.** Preserve the affected artifact, diff revisions, request root cause and recipient scope, and obtain a corrected publication plus downstream advisory where warranted.

## Confidentiality-Safe Intake

When prefixes or documents cannot be shared, ask for structural facts only:

- RIR region and whether the reporting company independently controls the space;
- whether cores or IPX infrastructure are shared;
- whether a hosted/MVNO/network-extension relationship exists;
- document revision or effective date;
- whether Network Owner, VLAN, TADIG, ASN, or provider labels are present;
- whether several unrelated organizations are affected;
- whether any private or public advertisement was observed.

Do not treat the inability to disclose exact ranges as a blocker to a useful risk assessment.

## Required Reporting Shape

Use a layered conclusion such as:

- **Reference-data integrity:** suspected / probable / confirmed
- **Configuration exposure:** possible / credible / observed
- **Private interconnect routing:** unverified / checked clean / observed
- **Public BGP impact:** no evidence / observed
- **Malicious intent:** no evidence unless independently supported

Explicitly state that incorrect reference metadata does not itself transfer RIR ownership, modify RPKI, or prove a route hijack. Also state any credible provisioning or allowlist risk.

## Detailed Reference

For IR.21/RAEX-specific semantics, private-IPX verification, and an escalation checklist, read `references/confidential-telecom-routing-metadata-anomalies.md`.

## Pitfalls

- Calling a metadata anomaly a BGP hijack without route evidence.
- Treating clean public route collectors as proof that private GRX/IPX propagation never occurred.
- Assuming every third-party prefix is invalid without checking explicit hosting or delegated ownership.
- Assuming a normal roaming agreement justifies listing a partner’s independently controlled address space.
- Reporting “nothing found online” without explaining the member-only visibility boundary and naming the standards and incident surfaces checked.
- Asking for sensitive prefixes when non-secret relationship facts are sufficient for classification.
- Treating vendor marketing as equivalent to a standards body; use it only for implementation examples and qualify it.

## Verification Checklist

- [ ] Governing field semantics verified against a current authoritative source.
- [ ] Registry, public routing, private routing, and metadata layers separated.
- [ ] Legitimate shared-infrastructure exceptions considered.
- [ ] Public negative findings timestamped and scoped.
- [ ] Downstream automation/configuration risk assessed.
- [ ] Conclusions distinguish evidence from inference.
- [ ] Correction, root-cause, recipient-scope, and routing-history questions supplied.
