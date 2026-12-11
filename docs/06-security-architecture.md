# 6 Security Architecture

## Trust boundaries

```mermaid
flowchart LR
  subgraph TB0[Untrusted]
    EXT[Internet content]
  end
  subgraph TB1[Low trust]
    WS[Workstations]
    DSP[Dev Spaces workspaces<br/>run arbitrary code]
  end
  subgraph TB2[Medium trust]
    TEST[Test cluster]
    RHDH[Developer Hub]
  end
  subgraph TB3[High trust]
    GIT[GitLab protected branches]
    BUILD[Build cluster]
    REG[Quay release repos]
  end
  subgraph TB4[Very high trust]
    HUB[Hub + hosted control planes<br/>Admin network]
    KEY[HSM release key]
    REKOR[Rekor log]
  end
  EXT == scan + verify ==> TB3
  WS --> DSP --> GIT
  GIT == reviewed merge ==> BUILD
  BUILD == signed ==> REG
  REG == release approval ==> KEY
  BUILD -. outbound only .-> HUB
```

Each `==>` arrow is a control point. Content only crosses it after a check (review, signature, scan, approval).

## Identity and access

```mermaid
flowchart LR
  AD[(Corporate AD)] -- LDAPS sync --> KC[Keycloak<br/>MFA: TOTP / WebAuthn]
  KC -- OIDC --> OCP[OpenShift OAuth]
  KC -- OIDC --> TOOLS[RHDH, GitLab, Quay,<br/>ACS, Argo CD, TPA]
  KC -- OIDC identity --> FUL[Fulcio<br/>keyless signing]
  OCP -- groups to RBAC --> NS[Namespaces]
```

- One identity per person; groups from AD drive RBAC in every tool (ORP.4.A18).
- MFA for all users; hardware tokens for admins (ORP.4.A21, USER.PM.C10).
- Admin accounts separate from daily accounts (OPS.1.1.2.A22). `kubeadmin` removed after install.
- Hosted clusters use direct authentication with external OIDC (Keycloak). There is no OAuth server, and users never reach the control-plane network.
- The Hub and hosted control planes use a separate admin Keycloak in the Admin network. User identities cannot log in there.
- Break-glass account sealed, use alarmed in SIEM.
- Quarterly access recertification exported from Keycloak and RBAC (ORP.4.A3, PROD.PM.C.4).

## Keys and secrets

| Key | Where | Used for | Control |
|-----|-------|----------|---------|
| Release signing key | HSM | Release signer on Services security nodes, one signature per approved release | Signing role bound to the release signer; M-of-N quorum only for key generation, backup and restore; every signature alerted (USER.PM.C6, CON.1.A4) |
| Fulcio CA | HSM | Short-lived build certs, issued automatically | Trusts only the Build cluster's OIDC issuer |
| Rekor / Trillian keys | Secret store | Transparency log | Backup, restricted SA |
| TLS certs | Corporate PKI via cert-manager | Ingress, API, mTLS | Auto-rotation |
| App secrets | Secret store → External Secrets | Workloads | Never in Git, never in images (SYS.1.6.A8) |

## Logging and detection

```mermaid
flowchart LR
  A[API audit logs] --> V[Vector collector]
  N[Node journald / auditd] --> V
  C[Container logs] --> V
  ACS[ACS runtime alerts] --> SIEM
  FIO[File Integrity alerts] --> SIEM
  CO[Compliance scan results] --> SIEM
  V -- zone A5 --> L[(LokiStack on Hub<br/>90 days)]
  L --> SIEM[(SIEM / SOC<br/>1 year)]
  SIEM --> ARCH[(Archive per<br/>retention policy)]
```

Logs are write-once for tenants, readable by the security team only (OPS.1.1.5.A10). Retention and data protection rules for session recordings and activity logs are in [Policies](10-policies.md#logging) (CON.2). All nodes sync time (OPS.1.1.5.A4).

## Threat model (STRIDE summary)

Kept as code in the platform repo and reviewed on each major change (PROD.DEV.C.4).

| Threat | Example | Mitigation |
|--------|---------|------------|
| **S**poofing | Stolen developer credentials | MFA, short sessions, signed commits |
| **T**ampering | Malicious change to pipeline or base image | Pipelines from protected repo, hermetic build, provenance, Conforma check |
| **T**ampering | Poisoned dependency | Dependency proxy with allow-list, checksum pinning, TPA + ACS scan |
| **R**epudiation | Admin denies change | GitOps history, API audit log, Rekor log |
| **I**nformation disclosure | Source exfiltration from workspace | Egress firewall, no internet, DLP on ingress, namespace isolation |
| **D**enial of service | Runaway build | ResourceQuota, LimitRange, separate build cluster |
| **E**levation of privilege | Container escape | `restricted-v2` SCC, SELinux, ACS runtime policies, dedicated nodes |
| **E**levation of privilege | Misuse of signing key | HSM role bound to release signer, PO approval, alert per signature, never reachable from Build |
