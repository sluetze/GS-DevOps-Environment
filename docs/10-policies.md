# 10 Policies (key settings)

These are the settings the architecture depends on. The ISB writes the full policy texts (reference document A.0) and puts them into force. Values marked *proposal* need a decision.

## Logging

| Topic | Rule | Ref |
|-------|------|-----|
| Sources | API audit logs, node journald and auditd, container logs, ACS, Compliance and File Integrity results, bastion session recordings | OPS.1.1.5.A3 |
| Path | Vector in every cluster → LokiStack ingestion VIP in the Admin *logging* zone → SIEM | OPS.1.1.5.A6 |
| Retention | Online 90 days in LokiStack (covers the SOC's detection and investigation window); security events 1 year in SIEM; then archive or delete as the data protection concept says. *Proposal* | OPS.1.1.5.A8, OPS.1.2.2 |
| Access | Security team only; tenants see only their own namespaces' application logs | OPS.1.1.5.A10 |
| Personal data | Session recordings and developer activity logs are used only for security and audit purposes. No performance monitoring. Access is logged. Needs a works council agreement and an entry in the record of processing activities. | CON.2, OPS.1.1.5.A5 |
| Time | All systems sync to internal NTP | OPS.1.1.5.A4 |

## Cryptography and signing

| Key | Used by | Authorisation |
|-----|---------|---------------|
| Fulcio CA key (HSM) | Fulcio, automatically, for short-lived build certificates | Pipeline OIDC identity from the Build cluster only |
| Tekton Chains key | Chains controller, automatically | Not mounted into build tasks |
| Release key (HSM) | Release signer on Services security nodes | One signature per release after the PO approval is recorded |
| All HSM keys | Key generation, backup, restore, deletion | M-of-N key custodians (quorum) |

Quorum protects the **administration** of keys. Individual signatures are authorised by the identity and approval checks above, and every signature is logged and alerted (CON.1.A4, USER.PM.C6).

## Backup and disaster recovery

| Object | Method | RPO | RTO *(proposal)* |
|--------|--------|-----|-----|
| Hub etcd | etcd backup | 1 h | 4 h |
| Hosted control planes | OADP on Hub (HyperShift plugin) to site B | 1 h | 4 h on the standby Hub |
| Namespaces and PVs | OADP in each hosted cluster | 24 h | 1 day |
| GitLab, Quay, TPA, Rekor databases | Application-consistent backup + OADP | 1 h | 4 h |
| HSM keys | HSM backup under quorum, offline at site B | on change | 1 day |

Restore is tested every quarter (CON.3.A15). Backups are encrypted (CON.3.A13).

## Patching and vulnerability feeds

| Topic | Rule | Ref |
|-------|------|-----|
| Platform | EUS channel, monthly window. Staging Hub first, then Test, Dev, Build, Services, then the Hub | OPS.1.1.3.A15 |
| Critical CVEs in the platform | Out-of-band within 7 days | OPS.1.1.3.A15 |
| Vulnerability feeds | ACS offline vulnerability bundle, Clair updater bundle, and TPA CSAF/OSV data are imported **daily** through the mirror. Alert if a feed is older than 48 h | PROD.FIX.A.4, SYS.1.6.A14 |
| Base images | Rebuild and redeploy within 7 days of a fixed critical CVE in a UBI base image | SYS.1.6.A14 |

## Security update timelines

For software the organisation produces (PROD.FIX.A.1). *Proposal*:

| CVSS | Fix available to users |
|------|------------------------|
| Critical (9.0+) | 7 days |
| High (7.0–8.9) | 30 days |
| Medium | Next regular release, at most 90 days |
| Low | Next regular release |

Advisories and VEX are published with each fix (PROD.FIX.A.10).

## Build hardening

The build hardening flags are part of each build task. Conforma rejects artifacts whose provenance doesn't show them (PROD.DEV.I.1–2).

| Language | Required |
|----------|----------|
| C/C++ | `-O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fPIE -pie -Wl,-z,relro,-z,now`, `-fcf-protection` on x86 |
| Go | `-trimpath`, `CGO_ENABLED=0` unless needed, `-buildmode=pie` |
| Java | Pinned JDK from mirror, dependency verification on |
| Containers | UBI base images, non-root user, no shell in runtime images where possible |
| All | Compiler warnings as errors in release builds, SAST gate, reproducible build check |

## Release archive

- Quay release repositories are **tag-immutable**.
- Each release (artifacts, SBOM, provenance, signatures, release notes, test report) is also copied to WORM object storage at site B, with object lock.
- Kept for the support period plus 10 years (*proposal*) (PROD.DEV.L.1, OPS.1.2.2).

## Import and malware scanning

```mermaid
flowchart LR
  SRC[Red Hat CDN,<br/>upstream registries,<br/>package repos] --> DL[Download<br/>mirror zone]
  DL --> SIG{Signature /<br/>checksum OK?}
  SIG -- no --> REJ[Reject + alert]
  SIG -- yes --> AV[Malware scan<br/>2 engines]
  AV -- hit --> REJ
  AV -- clean --> VS[Vulnerability + licence scan<br/>SBOM generation]
  VS --> Q[(Quarantine repo)]
  Q -- approval or<br/>auto-rule --> PUSH[Push to Quay /<br/>dependency proxy]
```

- Red Hat content: GPG and sigstore signatures are verified. Community content: checksums plus allow-list.
- Two malware engines from different vendors (OPS.1.1.4).
- New packages need approval. Updates of approved packages pass on an auto-rule if all checks are clean (CON.8.A6, PROD.DEV.G.1–3).

## Plug-ins and extensions

| Tool | Rule | Ref |
|------|------|-----|
| Dev Spaces | Internal, air-gapped Open VSX registry with an allow-list of extensions. Developers can't sideload `.vsix` files | USER.PM.C4, APP.6.A11 |
| Developer Hub | Dynamic plug-ins only from the internal registry, enabled by GitOps allow-list | USER.PM.C4 |
| OpenShift | Operators only from the mirrored, filtered Red Hat catalogs | APP.4.4.A16 |
