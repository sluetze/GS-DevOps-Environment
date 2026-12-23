# 7 Security operations

Business processes P2 and P5. Grundschutz++ practices BER, DET, REA, NOT.

## Identity

```mermaid
flowchart LR
  HR[HR event] --> AD[(AD)]
  AD --> KU[Keycloak<br/>user realm]
  AD2[(Admin directory)] --> KA[Admin Keycloak<br/>on the Hub]
  KU -- OIDC --> TOOLS[GitLab, Quay, Developer Hub,<br/>Dev Spaces, OpenShift AI]
  KU -- OIDC --> HC[Hosted clusters]
  KA -- OIDC --> HUB[Hub, ACM, ACS, GitOps]
  KA --> BAST[Bastion]
  GIT[Grant in Git<br/>reason, approver, end date] --> KU
```

| Topic | Rule | Controls |
|---|---|---|
| Accounts | One per person and purpose. Admin accounts are separate. No shared accounts. | BER.2.1, BER.3.5, BER.3.6 |
| Login | Phishing-resistant (WebAuthn). Hardware token for admins and approvers. | BER.5.8, BER.5.9 |
| Rights | Role groups, approved in Git, with an end date. Admin rights only for the task. | BER.4.1, BER.4.1.1, BER.4.1.2, BER.4.2 |
| Review | Quarterly by owners; daily automatic comparison of Git and cluster | BER.4.4, BER.4.4.1 |
| Leavers | Account disabled and sessions ended the same day | BER.2.5, BER.3.9 |
| Emergency | Sealed account per cluster and Keycloak. Use raises an alert. | BER.3.18, BER.3.19 |
| Workloads | Own service account with short-lived tokens | BER.3.17 |

BSI publishes a draft [Keycloak component definition](https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek/tree/main/implementation_layer/Keycloak) with settings per Grundschutz++ control. Use it as the baseline for both Keycloaks.

## Keys

| Key | Place | Use | Release of use |
|---|---|---|---|
| Release key | HSM | Signer | One signature per approved release |
| Fulcio CA | HSM | Short-lived build certificates | Identity of the Build cluster |
| Bucket and disk keys | Secret store, TPM | Encryption | Automatic, per project or node |
| TLS keys | cert-manager, site PKI | Ingress, mTLS | Automatic renewal |
| Pseudonymisation and data signing keys | Production | Data sets | Production; not in this domain |

- HSM administration needs 3 of 5 custodians (BER.5.1.3, BER.7.7).
- A **key register** lists owner, purpose, algorithm, expiry and status of each key (BER.7.3). An alert is raised 30 days before expiry (BER.7.14).
- Algorithms and key lengths follow BSI TR-02102 (BER.7.1, BER.7.2).
- A key is used for one purpose only (BER.7.9). Secrets never enter Git (KONF.1.5).

## Detection and response

```mermaid
flowchart LR
  subgraph src[Sources]
    K[Kubernetes audit]
    N[Node audit]
    T[Tool, Keycloak and<br/>bucket logs]
    F[Firewalls]
    R[Terminal recordings]
  end
  ACS[ACS runtime] --> SIEM
  FIO[File integrity,<br/>compliance scans] --> SIEM
  K & N & T & R --> L[(Log store<br/>90 days)] --> SIEM[(SIEM<br/>1 year)]
  F --> SIEM
  SIEM --> SOC{SOC}
  SOC -- alert --> OC[On-call platform team]
  ACS -- automatic: stop pod --> C[Cluster]
```

| Topic | Rule | Controls |
|---|---|---|
| Content | Time, source and target of each security event; logins; privileged actions; commands | DET.3.1.1, DET.3.2.1, DET.3.2.2, DET.3.2.7 |
| Protection | Separate store, write-once, no access for administrators of the source | DET.3.6, DET.3.7 |
| Self-check | Alert if a source is silent; daily test event | DET.4.1, DET.4.3 |
| Baselines | Process and network baseline per workload; login anomalies | DET.4.7, DET.4.7.1, KONF.7.4 |
| First reaction | ACS stops the pod. The SOC decides on isolation of the project. | REA.2.2 |
| Staff data | Used for security only. Needs a works council agreement. | GC.3.1.1 |

## Vulnerabilities

```mermaid
flowchart LR
  A[Advisories, CSAF, OSV<br/>daily import] --> M[Match with SBOMs<br/>TPA, ACS, Clair]
  E[External report E7] --> REG
  S[Scans, penetration tests] --> REG
  M --> REG[(Vulnerability register)]
  REG --> P[Prioritise:<br/>exploited? exposed?]
  P --> FIX[Patch or rebuild]
  P --> VEX[Not affected: VEX]
  P --> RISK[Cannot fix: risk owner,<br/>end date]
```

DET.5.1 to DET.5.12 apply. Critical findings are fixed within 7 days, high within 30 days. An alert is raised when feed data is older than 48 hours.

## Backup and recovery

All values are proposals.

| Object | Backup | Data loss at most | Back in service |
|---|---|---|---|
| Hub and hosted control planes | Hourly to site B | 1 h | 4 h |
| GitLab, Quay, Rekor, TPA, Keycloak | Hourly, application-consistent | 1 h | 4 h |
| Other volumes, models, metadata | Daily | 24 h | 1 day |
| HSM keys | At every change, under quorum | none | 1 day |
| Data sets D2 | None, requested again | – | – |

Backups are encrypted, versioned and stored at site B, with a weekly offline copy (NOT.4.7, NOT.4.8, NOT.4.11, NOT.4.13). A restore is tested every quarter, and a full recovery at site B every year (NOT.4.15.1, NOT.3.8).

**Restart order** (NOT.3.5): network and basic services → HSM → Hub → Services → Build → Test, Development, Data Science. The restart is complete when a test release is built, signed and verified (NOT.3.5.1).

## Retention

| Data | Kept for |
|---|---|
| Logs | 90 days online, 1 year in the SIEM |
| Terminal recordings | 90 days |
| Data sets D2 | At most 180 days, end of project at the latest |
| Release archive (source, SBOM, provenance, build images, documents) | Support period of the product plus the legal period |
