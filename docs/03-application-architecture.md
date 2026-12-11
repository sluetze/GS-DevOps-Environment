# 3 Application Architecture

## Building blocks

TOGAF Architecture Building Blocks (ABB, *what*) mapped to Solution Building Blocks (SBB, *with which product*).

| ABB | SBB | Main Grundschutz / TR link |
|-----|-----|-----------------------------|
| Developer portal and golden paths | **Red Hat Developer Hub** (Backstage), dynamic plug-ins from an allow-list only | CON.8.A11, PROD.PM.A.5, USER.PM.C4 |
| Cloud workspaces | **OpenShift Dev Spaces** in **OpenShift sandboxed containers** (Kata) | CON.8.A3, USER.PM.C10, SYS.1.6.A26 |
| IDE extension registry | Internal Open VSX registry with allow-list | USER.PM.C4, APP.6.A11 |
| Source control | GitLab self-managed (on-prem) | CON.8.A10, PROD.DEV.H.1 |
| CI / build | **OpenShift Pipelines** (Tekton) + **Tekton Chains** | PROD.DEV.I.3–4, APP.4.4.A10 |
| Release policy check | **Conforma** (Enterprise Contract) | PROD.PM.A.14, SYS.1.6.A13 |
| Signing and transparency log | **Red Hat Trusted Artifact Signer** (Sigstore: Fulcio, Rekor) | PROD.REL.1, USER.PM.C6 |
| SBOM / VEX / vulnerability analysis | **Red Hat Trusted Profile Analyzer** | PROD.DEV.L.1–2, PROD.FIX.A.4, A.10 |
| Container registry | **Red Hat Quay** (with Clair) | SYS.1.6.A4, A.12 |
| Dependency proxy | Artifact repository (e.g. Nexus) fed by the [import pipeline](10-policies.md#import-and-malware-scanning) | CON.8.A6, PROD.DEV.G.1, OPS.1.1.4 |
| Container security | **Red Hat Advanced Cluster Security** | SYS.1.6.A6, A.24, APP.4.4.A11, A.18 |
| Cluster lifecycle, control planes | **Hosted Control Planes** (multicluster engine) on the Hub | APP.4.4.A14–A15, NET.1.1.A21 |
| Multi-cluster management | **Red Hat Advanced Cluster Management** | OPS.1.1.7, APP.4.4.A13 |
| Configuration delivery | **OpenShift GitOps** (Argo CD) | APP.4.4.A2, OPS.1.1.7.A14 |
| Compliance scanning | **Compliance Operator** (`ocp4-bsi`, `ocp4-bsi-node`, `rhcos4-bsi`) + **File Integrity Operator** | APP.4.4.A13, CON.8.A19, DER.1.A18 |
| Identity broker | **Red Hat build of Keycloak** | ORP.4.A18, A.21 |
| Secrets | External Secrets Operator + vault (e.g. HashiCorp Vault) | SYS.1.6.A8, APP.4.4.A8 |
| Logging | **OpenShift Logging** (Vector, LokiStack) → SIEM | OPS.1.1.5, SYS.1.6.A7 |
| Monitoring | OpenShift monitoring (Prometheus, Alertmanager) | OPS.1.1.7.A15 |
| Backup / restore | **OADP** (Velero) + etcd backup | CON.3, APP.4.4.A5 |
| Storage | **OpenShift Data Foundation** (encrypted) | APP.4.4.A20 |

Bold items are Red Hat products. Most of the supply-chain blocks are bundled in **Red Hat Advanced Developer Suite – software supply chain**.

## Tool requirements catalogue

Every tool is selected against this catalogue, and a selection record is kept for each one (USER.PM.A.2, B.1–B.2, APP.6.A1–A3, A.7).

| # | Requirement | Weight |
|---|-------------|--------|
| T1 | Runs fully disconnected on OpenShift; installed from signed artifacts | must |
| T2 | SSO via OIDC (Keycloak); RBAC mapped from groups; no local admin accounts in daily use | must |
| T3 | Audit log of security-relevant actions, exportable to SIEM | must |
| T4 | Vendor support and security advisories (CSAF) for the whole operating period | must |
| T5 | Backup and restore procedure; HA option | must |
| T6 | Plug-ins can be restricted to an allow-list | must, if plug-ins exist |
| T7 | Data encrypted in transit and at rest | must |
| T8 | Supported by Red Hat Developer Hub and OpenShift Pipelines integrations | should |
| T9 | Proven in the public sector; certifications (e.g. BSI C5, CC) | should |

| Tool slot | Candidate | Selection record |
|-----------|-----------|------------------|
| Source control | GitLab self-managed | open |
| Secret store | e.g. HashiCorp Vault | open |
| Dependency proxy | e.g. Sonatype Nexus | open |
| Malware engines (import) | two vendors | open |
| Red Hat products | as listed above | one record for the Red Hat portfolio |

## Component view

```mermaid
flowchart LR
  subgraph Dev[Development cluster]
    DS[Dev Spaces]
    RHDH[Developer Hub]
  end
  subgraph Svc[Services cluster]
    GIT[(GitLab)]
    NX[(Dependency proxy)]
    Q[(Quay)]
    TAS[Trusted Artifact Signer]
    TPA[Trusted Profile Analyzer]
    ARGO[App GitOps]
  end
  subgraph Build[Build cluster]
    PL[Pipelines + Chains]
    CF[Conforma]
  end
  subgraph Test[Test cluster]
    APP[App under test]
  end

  DS -- push --> GIT
  RHDH -- templates --> GIT
  GIT -- webhook --> PL
  NX -- deps --> PL
  PL -- image + attestation --> Q
  PL -- sign --> TAS
  PL -- SBOM --> TPA
  CF -- verify --> Q
  Q -- pull --> APP
  ARGO -- deploy --> APP
```

Cross-cutting services, left out of the diagram for readability:

- **Keycloak** authenticates users for every tool via OIDC (see [Security Architecture](06-security-architecture.md)).
- **ACS** has Central on the Hub and a sensor plus admission controller on every hosted cluster.
- **ACM** and **platform GitOps** on the Hub push configuration and governance policies to every cluster.
- Every cluster above is a hosted cluster: its control plane runs on the Hub (see [Technology Architecture](04-technology-architecture.md)).

## Supply-chain flow (build to release)

```mermaid
sequenceDiagram
  autonumber
  actor D as Developer
  participant G as GitLab
  participant P as Pipelines (build cluster)
  participant N as Dependency proxy
  participant Q as Quay
  participant T as TAS (Fulcio/Rekor)
  participant A as TPA
  participant S as ACS
  participant C as Conforma
  actor PO as Product owner
  participant RS as Release signer (Services)
  participant H as HSM

  D->>G: Merge request (signed commits)
  G->>G: Reviewer approves (not author)
  G->>P: Trigger on merge
  P->>N: Fetch pinned deps (checksums)
  P->>P: Hermetic build, SAST, unit tests
  P->>Q: Push image
  P->>T: Sign image, provenance (SLSA)
  P->>A: Upload SBOM
  S->>Q: Scan image, check policies
  P->>C: Verify signature, provenance, SBOM, scans
  C-->>P: Pass / fail
  P->>Q: Promote to test repo
  Note over P,Q: Deploy to test cluster, run tests
  PO->>G: Approve release (protected environment)
  G->>RS: Start release pipeline
  RS->>C: Re-verify artifact
  RS->>H: Sign with release key
  RS->>T: Record in Rekor
  RS->>Q: Tag release (immutable)
  RS->>A: Publish VEX / advisory
```

Steps 9–11 are the build gate, and steps 13–19 the release gate. The Build cluster never talks to the HSM. Only the release signer on the Services security nodes does, and only after the PO's approval is recorded in GitLab. Images that fail are never promoted. ACS admission control on all clusters refuses unsigned images (SYS.1.6.A13).
