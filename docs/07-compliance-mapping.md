# 7 Compliance Mapping

Legend: **T** = technically enforced by the platform, **E** = platform produces evidence, **O** = organisational, outside the platform.

## Grundschutz modelling

Target objects (*Zielobjekte*) and the modules (*Bausteine*) applied to them.

```mermaid
flowchart TB
  subgraph ORG[Organisation - site ISMS]
    ISMS[ISMS.1] --- ORP[ORP.1 · ORP.2 · ORP.4 · ORP.5]
    CON[CON.1 · CON.2 · CON.3 · CON.8]
  end
  subgraph OPSL[Operations]
    OPS[OPS.1.1.2 · OPS.1.1.3 · OPS.1.1.5<br/>OPS.1.1.6 · OPS.1.1.7]
    DER[DER.1 · DER.2.1]
  end
  subgraph SYSL[Systems]
    K8S[APP.4.4 Kubernetes<br/>Hub + 4 hosted clusters]
    CTR[SYS.1.6 Containerisation<br/>Hub + 4 hosted clusters]
    NODE[SYS.1.1 · SYS.1.3<br/>RHCOS nodes]
    VIRT[SYS.1.5<br/>if virtualised]
  end
  subgraph APPL[Applications]
    TOOLS[APP.6 for each tool<br/>RHDH, GitLab, Quay, TAS, TPA, ACS, ...]
    DIR[APP.2.1 · APP.2.2<br/>Keycloak, AD]
    WEB[APP.3.2 web servers<br/>tool UIs]
  end
  subgraph NETL[Network]
    NET[NET.1.1 · NET.1.2 · NET.3.2]
  end
  ORG --> OPSL --> SYSL --> APPL
  NETL --- SYSL
```

| Target object | Modules |
|---------------|---------|
| DevOps environment (whole) | CON.8, OPS.1.1.3, OPS.1.1.6, OPS.1.1.7, DER.1, CON.3 |
| Hub cluster and each hosted cluster | APP.4.4, SYS.1.6, OPS.1.1.5 |
| RHCOS nodes (grouped) | SYS.1.1, SYS.1.3 |
| Each tool (RHDH, GitLab, Quay, ...) | APP.6 |
| Keycloak + AD | APP.2.1, APP.2.2, ORP.4 |
| HSM / key management | CON.1 |
| Admin, User, Developer networks | NET.1.1, NET.1.2, NET.3.2 (segmentation firewall) |

## APP.4.4 Kubernetes

| Req | Title | How | Type |
|-----|-------|-----|------|
| A1 | Separation of applications | Clusters by purpose; namespace per team/app | T |
| A2 | CI/CD automation planning | GitOps + Pipelines, documented in this repo | T/E |
| A3 | IAM for Kubernetes | Keycloak OIDC, group RBAC, no local users | T |
| A4 | Pod separation | SCC `restricted-v2`, SELinux MCS | T |
| A5 | Backup in cluster | OADP + etcd backup | T/E |
| A6 | Pod initialisation | Init containers only from signed images | T |
| A7 | Network separation | Default-deny NetworkPolicy, AdminNetworkPolicy | T |
| A8 | Protect config files | GitOps, secrets in secret store, etcd encryption | T |
| A9 | Service accounts | No automount, one SA per workload, ACS policy | T |
| A10 | Secure automation | Pipelines in build cluster, signed Tasks | T |
| A11 | Container monitoring | Monitoring, ACS runtime | T |
| A12 | Infrastructure apps | Hardened operators, infra nodes | T |
| A13 | Automated config audit | Compliance Operator BSI profiles, ACS | T/E |
| A14 | Dedicated nodes | Control planes on Hub HCP nodes; infra + security nodes tainted | T |
| A15 | Separation on node/cluster level | Separate services / build / dev / test clusters; control planes hosted on the Hub | T |
| A16 | Use of operators | OLM operators from mirrored Red Hat catalog | T |
| A17 | Node attestation | RHCOS secure boot + TPM; *verify scope in project* | T |
| A18 | Micro-segmentation | NetworkPolicy per workload, ACS network graph | T |
| A19 | High availability | `HighlyAvailable` hosted control planes, ODF replication | T |
| A20 | Encrypted storage | etcd encryption, ODF encryption, LUKS | T |
| A21 | Regular pod restart | Descheduler `LifecycleAndUtilization` profile | T |

## CON.8 Software development

| Req | Title | How | Type |
|-----|-------|-----|------|
| A1 | Roles | Role model, [Business Architecture](02-business-architecture.md) | O/E |
| A2 | Process model | RHDH templates encode the SDLC | O/T |
| A3 | Dev environment selection | This architecture | E |
| A5 | Secure system design | Design review MR, threat model as code | E |
| A6 | External libraries from trusted sources | Dependency proxy, allow-list, checksums | T |
| A7 | Development tests | SAST, unit tests mandatory in pipeline | T |
| A8 | Patches and updates | TPA + VEX, advisory process | T/E |
| A10 | Source version control | GitLab, protected branches, signed commits | T |
| A11 | Development policy | Published in RHDH TechDocs | O/E |
| A12 | Documentation | TechDocs next to code | E |
| A14 | Training | Tracked outside platform | O |
| A16 | Steering | Issue tracking in GitLab | O/E |
| A17 | Trusted tools | Red Hat supported, signed tools | T |
| A18 | Security audits of dev environment | ACS + Compliance reports, yearly pentest | E |
| A19 | Integrity check of dev environment | File Integrity Operator, signed images | T |
| A20 | Check external components | TPA + ACS scan, license check | T |
| A21 | Threat modelling | Template in every repo | E |
| A22 | Secure software design | Review gate in MR | E |

## SYS.1.6 Containerisation (summary)

| Reqs | How |
|------|-----|
| A1–A4, A9–A10 (planning, policy) | Documented here; image policy in ACS |
| A5 (separate admin network) | Admin network with bastion; hosted control-plane endpoints only there ([Network Architecture](05-network-architecture.md)) |
| A6, A12–A14 (secure images, release, update) | Red Hat UBI base images, Clair/ACS scan, Conforma gate, rebuild on base update |
| A7 (persistent logs) | Vector → LokiStack + SIEM |
| A8, A20 (secrets, config) | External Secrets, no secrets in images |
| A11, A15, A17–A19, A23 (runtime) | `restricted-v2` SCC, limits, read-only FS, no host mounts |
| A16 (remote admin) | No `oc exec` in build/release namespaces; ACS alert on exec |
| A21, A24, A26 (high) | SELinux, ACS runtime detection; sandboxed containers for Dev Spaces optional |
| A22 (forensics) | ACS process history, log retention |
| A25 (HA) | Replicas + PDBs |

## TR-03185 → platform

The full list of 205 requirements is the BSI audit spreadsheet. The table below shows how each group is covered.

| Group | Key requirements | Platform control | Evidence for audit | Type |
|-------|------------------|------------------|--------------------|------|
| USER.PM.A/B Planning, procurement | A.1–A.6, B.1–B.2 | Tool catalogue in RHDH with requirements per tool | Requirements catalogue, selection record | O/E |
| USER.PM.C IT operations | C2 tool chains, C5 CIA in lifecycle, C6 signing keys, C9 separate envs, C10 hardened access | This architecture, HSM, Hub + 4 hosted clusters, separate networks, MFA | Docs, HSM logs, cluster inventory | T/E |
| USER.PM.C7–C8 Audit, integrity | C7, C8 | Compliance Operator, File Integrity Operator | Scan reports | T/E |
| USER.PM.D Personnel | D.1–D.5 | RBAC groups mirror role model | Role model, RBAC export | O/E |
| USER.TESTREL Tool testing | A.1–A.16 | Test cluster, tool upgrades through GitOps | Test and approval records | O/E |
| USER.INST Installation | INST.1–9 | Disconnected install, signature verification, GitOps inventory | Git history, `oc-mirror` logs | T/E |
| USER.PATCH Patch/change | A.1–A.17 | GitOps change flow, RfC link, revert as rollback | MR + ticket per change | T/E |
| USER.DECOM | 1–2 | Removal via GitOps MR, access cleanup | Decom MR | T/E |
| PROD.PM General | A.1–A.15 | RHDH template creates security requirements, threat model, release checklist | Repo files, release record | O/E |
| PROD.DOC | A.1, B.1–B.6 | TechDocs versioned with code | Docs per release tag | E |
| PROD.DEV.A–F Design, review, tests | A.4 coding rules, C threat model, E.3 independent review, F dev tests | Linters, SAST, MR approval by non-author | MR history, scan reports | T/E |
| PROD.DEV.G Third-party | G.1–G.7 | Dependency proxy, checksums, TPA, ACS | SBOM, scan results | T |
| PROD.DEV.H Code management | H.1 | GitLab protected branches, signed commits | Repo settings export | T |
| PROD.DEV.I Build tools | I.1–I.4 | Hermetic, reproducible Tekton builds, logs kept, inputs from VCS only | SLSA provenance, build logs | T |
| PROD.DEV.L Inventory | L.1–L.2 | SBOM (CycloneDX/SPDX) per release in TPA | SBOM per version | T |
| PROD.TEST | A.1–A.17, D.1–D.2 | Test cluster, DAST, regression suite, tester ≠ developer | Test reports, approvals | T/E |
| PROD.REL | 1–2 | TAS signature, version = Git tag = image digest | Rekor entry, provenance | T |
| PROD.FIX Vulnerability mgmt | A.1–A.11 | TPA continuous CVE match, ACS alerts, VEX, PSIRT contact | Advisories, VEX, ticket SLAs | T/E |
| PROD.DECOM | 1–3 | Catalog lifecycle, access cleanup | Decom record | O/E |
| Part 2 (OSS) GV, LE, QA, BR, VM, DE | only if software is published as open source | Same pipeline; adds public `SECURITY.md`, licences, release notes | Public repo | O/E |
