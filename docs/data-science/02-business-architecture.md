# DS-2 Business Architecture

## Roles and separation of duties

The [DevOps role model](../02-business-architecture.md#roles-and-separation-of-duties) stays. Data science adds five roles. RBAC groups come from the corporate directory through Keycloak, as before.

| Role | May | May not |
|------|-----|---------|
| Data scientist | Work in workbenches of own approved projects; read datasets approved for the project; start pipelines | Approve own data request or export; see datasets of other projects; download data |
| ML engineer | Write training and serving pipelines; register models | Approve model release; read raw production data |
| Data owner | Approve data requests for their data; set expiry and allowed columns | Work in the project as data scientist |
| Data steward (output checker) | Review exports through the airlock (aggregates, models, code) | Check own project's exports; run the provisioning pipeline |
| Provisioning operator (production side) | Run and maintain the provisioning pipeline; manage pseudonymisation keys under four-eyes | Access the data science environment; see re-identification keys alone |
| DPO | Approve purpose and legal basis; sign off the DPIA; audit access | Operate any system |
| Production admin (Option A only) | Operate the enclave platform | Data science work in the enclave |

Data owner, data steward and data scientist of one project are always different people (ORP.1.A4, TR-03185 USER.PM.D.4). Grants come from an approved MR, never from a manual change.

```mermaid
flowchart LR
  subgraph Request
    DS[Data scientist]
  end
  subgraph Approve
    DO[Data owner]
    DPO[DPO]
  end
  subgraph Provide
    PO[Provisioning operator]
  end
  subgraph Check
    STW[Data steward]
  end
  DS -- data request MR --> DO
  DO -- columns, rows, expiry --> DPO
  DPO -- purpose, legal basis, DPIA --> PO
  PO -- dataset --> DS
  DS -- export request --> STW
  STW -- released output --> OUT[(GitLab / model registry /<br/>report)]
```

## Data science lifecycle

The lifecycle follows CRISP-DM and is mapped onto the TR-03185 phases of the [DevOps value stream](../02-business-architecture.md#value-stream-secure-software-lifecycle).

```mermaid
flowchart LR
  A[Project intake<br/>purpose, legal basis,<br/>DPIA] --> B[Data request<br/>minimised columns,<br/>expiry]
  B --> C[Provision<br/>subset, pseudonymise,<br/>sign]
  C --> D[Explore and<br/>prepare features]
  D --> E[Train and<br/>evaluate]
  E --> F[Output check<br/>airlock]
  F --> G[Package model<br/>build, sign, ML-BOM]
  G --> H[Release<br/>PO approval]
  H --> I[Monitor<br/>drift, bias]
  I --> J[Decommission<br/>delete data, revoke]
  I -. retrain .-> B
```

| Phase | TR-03185 / Grundschutz | Platform support | Evidence |
|-------|------------------------|------------------|----------|
| Project intake | PROD.PM.A.1–3; CON.2.A1 | RHDH software template "data science project" creates repo, `PURPOSE.md`, DPIA link, threat model, project group with end date | Repo, ticket with DPO approval |
| Data request | OPS.1.1.6.A11; PROD.TEST.A.10 | Request as YAML in the project repo (source, columns, filter, sample size, pseudonymisation profile, expiry). MR approved by data owner and DPO | Approved MR |
| Provision | CON.9.A2; CON.8.A10 | Option A: masked views granted. Option B: provisioning pipeline | Signed dataset manifest, provisioning log |
| Explore, train | CON.8.A7; OPS.1.1.5.A3 | OpenShift AI workbenches and pipelines, session recording | Pipeline runs, experiment metadata, recordings |
| Output check | CON.9.A5; DS3 | Airlock: export request reviewed by data steward | Export record |
| Package, release | PROD.DEV.I, L; PROD.REL | Model as OCI ModelCar image built in Build cluster, signed by TAS, Conforma gate | Provenance, ML-BOM, Rekor entry |
| Monitor | PROD.FIX.A.4 | TrustyAI drift and bias metrics in production serving | Metric history, alerts |
| Decommission | CON.6.A1; PROD.DECOM | Expiry job deletes buckets and views, revokes groups | Deletion report |

## Process: data access request

```mermaid
sequenceDiagram
  autonumber
  actor DS as Data scientist
  participant G as GitLab (project repo)
  actor DO as Data owner
  actor DPO as DPO
  participant TK as Ticket system
  participant ARGO as GitOps
  participant PP as Provisioning<br/>(prod side)
  participant ENV as DS environment

  DS->>G: MR: data-request.yaml (purpose, columns, filter, expiry)
  G->>G: CI: schema check, columns against data catalogue,<br/>pseudonymisation profile required for personal data
  DO->>G: Approve (data owner group)
  DPO->>G: Approve (DPO group), link to DPIA in ticket
  G->>TK: Record approval
  G->>ARGO: Merge: grant manifest (Keycloak group with end date,<br/>bucket or view binding)
  ARGO->>ENV: Create project namespace, quota, bucket / view grant
  G->>PP: Trigger provisioning (Option B) or view creation (Option A)
  PP-->>ENV: Dataset available
  Note over ARGO,ENV: At expiry: GitOps removes grant, expiry job deletes data,<br/>deletion report to ticket
```

## Process: output check (airlock)

Anything that leaves a data zone goes through the airlock: aggregated results, plots, trained models, and code that was written next to the data.

```mermaid
sequenceDiagram
  actor DS as Data scientist
  participant AL as Airlock bucket<br/>(outgoing, per project)
  participant SCAN as Automated checks
  actor STW as Data steward
  participant TGT as Target<br/>(GitLab, model registry, report share)

  DS->>AL: Place export + export request (what, why, recipient)
  AL->>SCAN: Run checks
  SCAN->>SCAN: Notebook outputs stripped?<br/>Pseudonyms, IDs, free text found?<br/>Small cell counts (< k)?<br/>Model: membership-inference test score
  SCAN-->>STW: Findings
  STW->>AL: Approve or reject (four-eyes, not own project)
  AL->>TGT: Release approved content, signed with airlock key
  Note over AL,TGT: Every export is logged with hash, requester, checker
```
