# Confidential Telecom Routing-Metadata Anomalies

## IR.21/RAEX interpretation

For GSMA IR.21 Section 17, distinguish these fields and relationships:

- address range used for GRX/IPX data roaming;
- IPX VLAN;
- Network Owner;
- applicable TADIG code(s);
- MNO ASN, which should not be confused with a GRX/IPX provider ASN;
- named GRX/IPX provider.

The section describes addresses/ranges of operator nodes connected to the inter-PMN backbone and may be used for firewall and border-gateway configuration. A third-party range can therefore be operationally consequential even when it is not advertised publicly.

Third-party ranges may be legitimate when they are explicitly attributable to hosted networks, MVNOs, shared cores, MOCN/network extension, delegated infrastructure, roaming/service hubs, or another named Network Owner. Independently controlled partner space appearing solely because the companies have bilateral roaming agreements is not a valid inference from the relationship.

Several unrelated third-party owners in one publication favors a systematic source-data or transformation problem—bad import/export scope, copied template, stale spreadsheet, mapping error, or malformed query—over a single typographical error. Present this as a hypothesis until the publisher confirms root cause.

## Evidence layers

1. **Registry ownership** — RIR/RDAP allocation and delegated organization.
2. **Public routing** — global BGP origin/history and RPKI authorization.
3. **Private interconnect routing** — GRX/IPX-facing RIBs, route-server views, update logs, import/export policy, and provider telemetry.
4. **Reference/configuration metadata** — IR.21/RAEX records used to build firewall rules, border policy, inventories, and provisioning workflows.

An incorrect IR.21 entry does not transfer RIR ownership, modify RPKI, authorize a public origin, or prove hijacking. It can still produce false whitelisting, incorrect prefix attribution, duplicate ownership, or automated policy changes. Public BGP monitors generally cannot prove that a prefix was never propagated privately over GRX/IPX.

## Public research sequence

1. Search exact operator legal and commercial names with `IR.21`, `RAEX`, `GRX`, `IPX`, `routing`, `prefix`, `ASN`, `route leak`, and the publication date.
2. Search standards-body pages, public news, operator notices, and implementation/vendor discussions.
3. Verify field semantics in the latest authoritative specification.
4. Timestamp any negative finding and list the surfaces checked. Explain that GSMA-member or bilateral incident handling may leave no public trace.
5. Use vendor sources only to illustrate ingestion/automation patterns; qualify them and do not substitute them for the standard.

## Confidentiality-safe questions

When exact prefixes cannot be disclosed, ask:

- Does the reporting company independently control the range, and which RIR manages it?
- Are the cores, IPX VLAN, ASN, or interconnect infrastructure shared?
- Is there any hosted-network, MVNO, MOCN, network-extension, or delegated-service relationship?
- Does the anomalous row name the reporting company, publisher, or another entity as Network Owner?
- Are several unrelated companies represented?
- Was any route observed publicly or on the private interconnect?
- What are the document revision and effective/publication dates?

These answers are sufficient to distinguish a plausible shared-infrastructure entry from probable reference-data contamination without requesting sensitive addressing.

## Escalation and verification checklist

Preserve the affected PDF/XML/API output, distribution notification, revision metadata, and a file hash. Diff the previous revision and ask the publishing operator plus the exchange/platform owner:

- Was the bad data in the canonical record, generated PDF, XML/API output, or all of them?
- What Network Owner, TADIG, VLAN, ASN, and provider labels were attached?
- Was it entered manually, converted from a spreadsheet, bulk imported, or published by API?
- When was it first introduced rather than merely last modified?
- Which recipients were notified or downloaded the revision?
- Could downstream systems have auto-ingested the data?
- Was the prefix ever advertised or redistributed on private GRX/IPX?
- Will a corrected revision and explicit recipient advisory be issued?

On the affected operator’s side, check:

- RIR/RDAP ownership;
- RPKI ROAs and public origin/history;
- private IPX-facing RIBs and update logs around the effective date;
- IPX-provider historical telemetry;
- local ingestion, firewall, allowlist, and partner-inventory systems;
- whether the publisher’s traffic could be incorrectly trusted as the affected prefix.

## Suggested conclusion language

> The evidence supports a probable reference-data integrity error. There is no evidence that registry ownership changed or that a public BGP hijack occurred. Because the field is used for interconnect firewall and border-policy configuration, downstream configuration exposure remains credible until the publisher identifies recipients, confirms private routing history, and issues a corrected revision.
