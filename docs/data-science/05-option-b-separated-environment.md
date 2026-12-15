# DS-5 Option B: Separated data science environment with a production data subset

Production data is **minimised and pseudonymised on the production side**, signed, and pushed one way into a **dedicated Data Science cluster** in the DevOps Environment. Data scientists never touch production.

## Architecture

```mermaid
flowchart TB
  subgraph PRODNET[Production network - production ISMS scope]
    PDB[(Primary databases)]
    subgraph PDP[P-DP Data provisioning zone - new]
      EXT[Extract from<br/>read replica / snapshot]
      PSEUDO[Subset +<br/>pseudonymise]
      RID[Re-identification<br/>check]
      SIGN[Sign manifest]
      KV[(Vault / HSM<br/>key K per project)]
    end
    KS[Production serving<br/>KServe]
  end

  subgraph DEVOPS[DevOps Environment]
    subgraph U5[U5 Data science VLAN - new hosted cluster]
      LAND[Landing endpoint<br/>verify signature]
      BKT[(Project buckets<br/>ODF, encrypted)]
      WB[Workbenches<br/>Kata]
      DSP[Pipelines, Kueue,<br/>GPU pool]
      MR[Model registry]
      AL[Airlock out]
    end
    subgraph U1[U1 Services]
      GL[(GitLab)]
      Q[(Quay)]
      NX[(Dependency proxy)]
      TAS[TAS / TPA]
    end
    BLD[U2 Build cluster]
    HUB[Hub: HCP pool C]
  end

  subgraph DEVNET[Developer network]
    VDI[D2 Data science VDI]
  end

  PDB --> EXT --> PSEUDO --> RID --> SIGN
  KV --> PSEUDO
  SIGN == F12 one-way push ==> LAND --> BKT
  VDI -- F14 --> WB
  BKT --> WB & DSP
  DSP --> MR --> AL
  WB --> AL
  AL -- F13 reviewed code --> GL
  AL -- F13 model artifact --> Q
  NX -- F13 packages --> WB
  GL --> BLD
  BLD -- ModelCar, signed --> Q
  Q -- signed model release --> KS
  U5 -. own CP .-> HUB
```

## Components

The Data Science cluster is an OpenShift AI cluster. Its components, project model and hardening are in [DS-9](09-openshift-ai-platform.md).

| ABB | SBB | Notes |
|-----|-----|-------|
| Data provisioning | Pipeline in the production provisioning zone (OpenShift Pipelines or a batch job), pseudonymisation engine (tool slot), production vault/HSM | Run by production operations. Profiles and requests from Git |
| Landing | S3 endpoint on tainted `landing` nodes; admission job verifies manifest signature and digests before data is moved into the project bucket | Rejects unsigned or altered packages |
| Workspaces | **OpenShift AI** workbenches (session-recording image), in **Kata** sandboxed containers | Same rule as Dev Spaces (ADR-16, SYS.1.6.A26) |
| Pipelines and training | OpenShift AI data science pipelines, Kueue quotas, Ray / Training Operator, GPU node pool | GPU nodes tainted; per-project queues |
| Experiment and model registry | OpenShift AI model registry; metadata include dataset digests | Lineage for ML-BOM |
| Feature store | Feast in OpenShift AI, offline store in the project bucket | No cross-project online store |
| Storage | **ODF** inside the Data Science cluster (not shared with Services), per-project buckets with own keys | Crypto-erase at expiry |
| Airlock | Outgoing bucket per project + check job + approval in GitLab | See [process](02-business-architecture.md#process-output-check-airlock) |
| Model packaging and release | Existing Build cluster, TAS, TPA, Conforma, release signer | Model becomes an OCI ModelCar image with SBOM, ML-BOM and provenance |
| Bias and drift | TrustyAI in production serving | PROD.FIX.A.4 analogue for models |

## Cluster layout

The Data Science cluster is a fifth hosted cluster on the Hub. Its control plane runs on a **new HCP node pool C**. It holds confidential data (C high) *and* runs untrusted code, so it fits neither pool A (Services/Build, integrity) nor pool B (Dev/Test, no production data). This extends ADR-13 and risk R3.

```mermaid
flowchart TB
  subgraph DSC[Data Science cluster - hosted, workers in U5]
    subgraph infra[infra]
      ING1[ingress default<br/>workbench UIs, from D2 only]
      ING2[ingress landing<br/>from P-DP only]
    end
    subgraph land[landing - tainted]
      LS[S3 landing + verifier]
    end
    subgraph wk[worker - Kata runtime]
      WB1[project-a workbenches]
      WB2[project-b workbenches]
    end
    subgraph gpu[gpu - tainted]
      TR[training pods]
    end
    ODF[(ODF, encrypted<br/>bucket per project)]
  end
  ING2 --> LS --> ODF
  ING1 --> WB1 & WB2
  WB1 & WB2 & TR --> ODF
```

| Isolation level | Control | Ref |
|-----------------|---------|-----|
| Project | Namespace per project, default-deny NetworkPolicy, own bucket and key, own Kueue queue. Workbenches of project A cannot reach bucket B | APP.4.4.A1, A7 |
| Pod | Kata VM per pod, `restricted-v2`, no host mounts | SYS.1.6.A26 |
| Cluster | Own hosted cluster and VLAN; no flows to Dev, Test or Build | APP.4.4.A15; USER.PM.C9 |
| Control plane | HCP pool C on the Hub | APP.4.4.A14 |

## Network

New zones:

| Zone | Contents | Separation |
|------|----------|------------|
| **U5** Data science | Workers and ingress VIPs of the Data Science cluster | VLAN + segmentation firewall |
| **D2** Data science access | VDI pool for data scientists, ML engineers, data stewards | Firewall. Clipboard out, file transfer, printing and USB redirection disabled |
| **P-DP** Data provisioning (production network) | Provisioning pipeline | Production firewall |

New flows, added to the [DevOps flow table](../05-network-architecture.md#allowed-flows). Everything not listed stays denied.

| # | From | To | Port | Purpose |
|---|------|----|------|---------|
| F12 | P-DP | U5 `landing` ingress | 443 | One-way push of signed dataset packages (S3 PUT). No reply data beyond HTTP status |
| F13 | U5 | U1 `internal` ingress | 443 | Git (airlock only), registry pull, dependency proxy, Quay push of airlock-released model artifacts |
| F14 | D2 | U5 `default` ingress | 443 | Workbench and dashboard UIs |
| F15 | D2 | U1 `default` ingress | 443 | GitLab UI for MRs and reviews |
| F2–F4 | U5 | A4 own CP VIP, agents VIP, A5 log VIP | 443 | As for every hosted cluster |

Key properties:

- **No flow from U5 to production.** Data comes in by push from production only (F12). Models go to production only as signed releases, through the existing release path.
- **No flow between U5 and U2, U3, U4.** The Development cluster never sees production-derived data. Dev and Test keep D0-only data.
- **D1 (normal developer workstations) cannot reach U5.** Only D2 VDI can.
- Git pushes from U5 come only from the airlock service account. Workbenches have no GitLab write token (DS3).

## Data provisioning pipeline

```mermaid
flowchart LR
  REQ[Approved data request<br/>from Git] --> EX[Extract from replica<br/>or snapshot]
  EX --> PRJ[Project columns<br/>filter rows<br/>sample]
  PRJ --> PS[Pseudonymise<br/>HMAC per project key]
  PS --> GEN[Generalise<br/>quasi-identifiers]
  GEN --> CHK{k / l check<br/>schema check<br/>no free text?}
  CHK -- fail --> REJ[Stop + alert<br/>data owner]
  CHK -- pass --> MAN[Manifest:<br/>digests, profile,<br/>request ID]
  MAN --> SG[Sign with<br/>provisioning key]
  SG --> PUSH[Push F12]
  PUSH --> VER{Landing:<br/>signature, digests,<br/>request still valid?}
  VER -- no --> REJ2[Quarantine + alert]
  VER -- yes --> BKT[(Project bucket,<br/>read-only for project)]
```

- Runs in production, under production operations. The DevOps Environment never pulls from production.
- The provisioning signing key is held in the production HSM. The landing verifier trusts only this key and checks that the request ID is approved and not expired.
- Each run produces a provisioning record (request, profile version, row counts, k/l report, digests) that goes to the ticket and the SIEM (CON.9.A2, OPS.1.1.6.A11 evidence).

## Model path to production

```mermaid
sequenceDiagram
  autonumber
  actor MLE as ML engineer
  participant MR as Model registry (U5)
  participant AL as Airlock
  actor STW as Data steward
  participant Q as Quay (quarantine repo)
  participant G as GitLab
  participant B as Build cluster
  participant C as Conforma
  actor PO as Product owner
  participant RS as Release signer

  MLE->>MR: Register model version (dataset digests, metrics)
  MLE->>AL: Export request for model
  AL->>AL: Format check (safetensors / ONNX, no pickle),<br/>membership-inference score, model card
  STW->>AL: Approve (four-eyes)
  AL->>Q: Push model artifact (digest)
  MLE->>G: MR: serving config referencing model digest
  G->>B: Build ModelCar image (hermetic, from digest)
  B->>B: SBOM + ML-BOM (CycloneDX), provenance
  B->>C: Verify airlock approval, provenance, scans
  PO->>G: Approve release
  G->>RS: Release pipeline: sign, Rekor, tag
  Note over RS: Production serving pulls the signed ModelCar<br/>(existing boundary to production)
```

The model inherits at least class D1. If the membership-inference test or the model card shows memorised personal data, the model stays D2 and may only be served inside production with the DPO's approval.

## B+: code-to-data for full-data training

Some models need the full production data set for the final training run. B+ adds this **without interactive access to production**:

```mermaid
sequenceDiagram
  autonumber
  actor MLE as ML engineer
  participant G as GitLab
  participant B as Build + release gate
  actor DO as Data owner
  participant J as Training job zone<br/>(production, P-DP)
  participant AL as Production airlock
  participant LAND as U5 landing

  MLE->>G: MR: training pipeline, developed and tested on the subset in U5
  G->>B: Build signed training image
  DO->>G: Approve full-data run (purpose, data scope)
  B->>J: Signed job spec + image (pull from Quay)
  J->>J: Admission: signature, approved request<br/>confidential container (attested)
  J->>J: Train on pseudonymised full data<br/>no interactive access, no network out
  J->>AL: Model + metrics only
  AL->>AL: Automated checks + data steward
  AL->>LAND: Push signed model (F12)
```

- The job is batch-only. Nobody can attach a shell; logs contain metrics only.
- The production side needs a small job zone (part of P-DP) with GPUs. It runs only images signed by the DevOps release signer.
- This keeps OPS.1.1.6.A13 intact: development and test happen in U5; production runs a **released, reviewed** artifact, as it would any software.

## What changes in the DevOps documents

| Document | Change |
|----------|--------|
| [04 Technology](../04-technology-architecture.md) | Fifth hosted cluster "Data Science", HCP pool C, GPU node pool |
| [05 Network](../05-network-architecture.md) | Zones U5, D2; flows F12–F15 |
| [07 Compliance](../07-compliance-mapping.md) | New target objects and modules, see [DS-7](07-compliance-mapping.md) |
| [09 Risk analysis](../09-risk-analysis.md) | Risks D1–D12 from [DS-8](08-risk-analysis.md) |
| [10 Policies](../10-policies.md) | Data science data handling, airlock, model format and import rules |
