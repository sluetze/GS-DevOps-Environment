# 7 Compliance Mapping

Legend: **T** = technically enforced by the platform, **E** = platform produces evidence, **O** = organisational, outside the platform, **P** = partly met (see risk analysis).

## BSI 200-2 method status

```mermaid
flowchart LR
  A0[A.0 Policies] --> A1[A.1 Structure analysis] --> A2[A.2 Protection needs] --> A3[A.3 Modelling] --> A4[A.4 GS-Check] --> A5[A.5 Risk analysis] --> A6[A.6 Implementation plan]
  classDef draft fill:#fff3cd,stroke:#a80;
  classDef todo fill:#f8d7da,stroke:#a33;
  class A0,A1,A2,A3,A4,A5 draft
  class A6 todo
```

| Reference doc | Where | Status |
|---------------|-------|--------|
| A.0 Policies | [Policies](10-policies.md) (key settings; full texts by the ISB) | draft |
| A.1 Structure analysis | Docs 01–05b; address plan to be added at build time | draft |
| A.2 Protection needs | [below](#protection-needs-a2) | draft, ISB sign-off open |
| A.3 Modelling | [below](#grundschutz-modelling-a3) | draft |
| A.4 Grundschutz-Check | [`compliance/grundschutz-check.csv`](../compliance/grundschutz-check.csv) | design status; re-check after build |
| A.5 Risk analysis | [Risk Analysis](09-risk-analysis.md) | draft |
| A.6 Implementation plan | Derived from the GS-Check `open` rows (owner, budget, date) | to do |

Amber = draft from this design, red = not started.

## Protection needs (A.2)

Ratings for confidentiality / integrity / availability. Target objects inherit the highest rating of the information they process (**maximum principle**). The Hub also gets the **accumulation effect**, because losing it stops every cluster's API.

| Information | C | I | A |
|-------------|---|---|---|
| Source code, threat models | high | high | normal |
| Release signing key, Fulcio CA key | very high | very high | high |
| Build provenance, SBOM, Rekor log | normal | very high | high |
| Released artifacts | normal | very high | high |
| Logs, session recordings (personal data) | high | high | normal |
| Test data (synthetic or anonymised only) | normal | normal | normal |

| Target object | C | I | A | Reason |
|---------------|---|---|---|--------|
| Hub cluster | high | very high | high | Accumulation: controls every cluster |
| Services cluster | high | very high | high | Source, artifacts, TAS, Rekor |
| Build cluster | high | very high | normal | Produces signed artifacts |
| Development cluster | high | high | normal | Source code in workspaces |
| Test cluster | high | high | normal | Pre-release builds, source in test images |
| HSM | very high | very high | high | Keys |
| Admin network | high | very high | high | Inherits from Hub |
| User network | high | very high | high | Inherits from Services/Build |
| Developer network, workstations | high | high | normal | Source code on screen and in caches |

**Consequence:** All workload clusters are at least *high*. *H* requirements of APP.4.4, SYS.1.6, NET.1.1 and CON.8 apply everywhere. Where one isn't implemented, the risk analysis covers it.

## Grundschutz modelling (A.3)

```mermaid
flowchart TB
  subgraph ORG[Organisation - inherited from site ISMS by reference]
    ISMS[ISMS.1] --- ORP[ORP.1 · ORP.2 · ORP.3 · ORP.4 · ORP.5]
    CON[CON.1 · CON.2 · CON.3 · CON.6 · CON.8]
    DERO[DER.2.1 · DER.2.2 · DER.3.1 · DER.4]
  end
  subgraph OPSL[Operations]
    OPS[OPS.1.1.2 · OPS.1.1.3 · OPS.1.1.4 · OPS.1.1.5<br/>OPS.1.1.6 · OPS.1.1.7 · OPS.1.2.2]
    DER[DER.1]
  end
  subgraph SYSL[Systems]
    K8S[APP.4.4 · SYS.1.6<br/>Hub + 4 hosted + staging Hub]
    NODE[SYS.1.1 · SYS.1.3<br/>RHCOS nodes]
    STO[SYS.1.8<br/>ODF storage]
    CL[SYS.2.1 + OS module<br/>PAW, developer clients]
    VIRT[SYS.1.5 if virtualised]
  end
  subgraph APPL[Applications]
    TOOLS[APP.6 per tool]
    WEB[APP.3.1 · APP.3.2<br/>tool UIs and APIs]
    DB[APP.4.3<br/>PostgreSQL of tools]
    DIR[APP.2.1 · APP.2.2<br/>Keycloak, AD]
  end
  subgraph NETL[Network]
    NET[NET.1.1 · NET.1.2 · NET.3.1 · NET.3.2]
  end
  ORG --> OPSL --> SYSL --> APPL
  NETL --- SYSL
```

| Target object | Modules |
|---------------|---------|
| DevOps environment (whole) | CON.8, OPS.1.1.3, OPS.1.1.4, OPS.1.1.6, OPS.1.1.7, OPS.1.2.2, DER.1, DER.2.2, CON.3 |
| Hub, staging Hub, each hosted cluster | APP.4.4, SYS.1.6, OPS.1.1.5 |
| RHCOS nodes (grouped by cluster) | SYS.1.1, SYS.1.3 |
| ODF storage | SYS.1.8 |
| Each tool (RHDH, GitLab, Quay, TAS, TPA, ACS, ...) | APP.6, APP.3.1, APP.3.2 |
| Tool databases (PostgreSQL) | APP.4.3 |
| Keycloak + AD | APP.2.1, APP.2.2, ORP.4 |
| HSM / key management | CON.1 |
| Admin workstations, developer workstations / VDI | SYS.2.1 + OS module (SYS.2.2.3 or SYS.2.3) |
| Switches, routers | NET.3.1 |
| Segmentation firewall | NET.3.2 |
| Admin, User, Developer networks | NET.1.1, NET.1.2 |
| Release archive | OPS.1.2.2 |

**Inherited by written reference** from the site ISMS: ISMS.1, ORP.1–5, CON.2, CON.6, DER.2.1, DER.3.1, DER.4, and INF.* for the data-centre rooms. This holds only if the certificate scope (*Informationsverbund*) includes those rooms and processes. CON.10 applies only if the software produced is a web application.

**Boundary to production:** Production runs outside this scope. Released artifacts leave through the Services `default` ingress (pull by production). No other path exists. This is the separation OPS.1.1.6.A13 asks for.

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
| A14 | Dedicated nodes | Control planes on Hub HCP node pools split by trust level; infra and security nodes tainted | T |
| A15 | Separation on node/cluster level | Separate services / build / dev / test clusters; control planes hosted on the Hub | T |
| A16 | Use of operators | OLM operators from mirrored Red Hat catalog | T |
| A17 | Node attestation | **Partly.** Secure boot and TPM-bound LUKS exist, but there is no attestation before a node joins. Residual risk in [R4](09-risk-analysis.md) | P |
| A18 | Micro-segmentation | NetworkPolicy per workload, ACS network graph | T |
| A19 | High availability | **Partly** until site B is live. HA within a site plus a standby Hub at site B ([DR](04-technology-architecture.md#disaster-recovery)), [R2](09-risk-analysis.md) | P |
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
| A21, A24, A26 (high) | SELinux, ACS runtime detection; **sandboxed containers (Kata) required for Dev Spaces** |
| A22 (forensics) | ACS process history, log retention |
| A25 (HA) | Replicas + PDBs |

## TR-03185 → platform

TR-03185 Part 1 has **169 requirements**. The Prüfspezifikation has 200 rows with an ID, and 31 of them are group headings. Part 2 (open-source projects) adds 20 more. Every requirement, with its planned evidence, is in [`compliance/tr-03185-evidence.csv`](../compliance/tr-03185-evidence.csv). The table below summarises the groups.

| Group | Key requirements | Platform control | Evidence for audit | Type |
|-------|------------------|------------------|--------------------|------|
| USER.PM.A/B Planning, procurement | A.1–A.6, B.1–B.2 | [Tool requirements catalogue](03-application-architecture.md#tool-requirements-catalogue), one selection record per tool | Catalogue, selection records | O/E |
| USER.PM.C IT operations | C2 tool chains, C5 CIA in lifecycle, C6 signing keys, C9 separate envs, C10 hardened access | This architecture, HSM, Hub + 4 hosted clusters, separate networks, MFA | Docs, HSM logs, cluster inventory | T/E |
| USER.PM.C7–C8 Audit, integrity | C7, C8 | Compliance Operator, File Integrity Operator | Scan reports | T/E |
| USER.PM.D Personnel | D.1–D.5 | RBAC groups mirror role model | Role model, RBAC export | O/E |
| USER.TESTREL Tool testing | A.1–A.16 | Staging Hub tests every platform and tool upgrade before production | Test and approval records | O/E |
| USER.INST Installation | INST.1–9 | Disconnected install, signature verification, GitOps inventory | Git history, `oc-mirror` logs | T/E |
| USER.PATCH Patch/change | A.1–A.17 | GitOps change flow, RfC link, revert as rollback | MR + ticket per change | T/E |
| USER.DECOM | 1–2 | Removal via GitOps MR, access cleanup | Decom MR | T/E |
| PROD.PM General | A.1–A.15 | RHDH template creates security requirements, threat model, release checklist | Repo files, release record | O/E |
| PROD.DOC | A.1, B.1–B.6 | TechDocs versioned with code | Docs per release tag | E |
| PROD.DEV.A–F Design, review, tests | A.4 coding rules, C threat model, E.3 independent review, F dev tests | Linters, SAST, MR approval by non-author | MR history, scan reports | T/E |
| PROD.DEV.G Third-party | G.1–G.7 | Dependency proxy, checksums, TPA, ACS | SBOM, scan results | T |
| PROD.DEV.H Code management | H.1 | GitLab protected branches, signed commits | Repo settings export | T |
| PROD.DEV.I Build tools | I.1–I.4 | Hermetic, reproducible Tekton builds; [hardening flags](10-policies.md#build-hardening) enforced by Conforma; logs kept; inputs from VCS only | SLSA provenance, build logs | T |
| PROD.DEV.L Inventory | L.1–L.2 | SBOM per release in TPA; immutable [release archive](10-policies.md#release-archive) | SBOM and archive per version | T |
| PROD.TEST | A.1–A.17, D.1–D.2 | Test cluster, DAST, regression suite, tester ≠ developer | Test reports, approvals | T/E |
| PROD.REL | 1–2 | TAS signature, version = Git tag = image digest | Rekor entry, provenance | T |
| PROD.FIX Vulnerability mgmt | A.1–A.11 | TPA CVE matching on [daily feeds](10-policies.md#patching-and-vulnerability-feeds), ACS alerts, VEX, PSIRT contact, [update timelines](10-policies.md#security-update-timelines) | Advisories, VEX, ticket SLAs | T/E |
| PROD.DECOM | 1–3 | Catalog lifecycle, access cleanup | Decom record | O/E |
| Part 2 (OSS) GV, LE, QA, BR, VM, DE | only if software is published as open source | Same pipeline; adds public `SECURITY.md`, licences, release notes | Public repo | O/E |
