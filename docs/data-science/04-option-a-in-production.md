# DS-4 Option A: Data science directly in production

Data scientists work **inside the production security domain**, next to the data. Data does not move out, so the effort goes into containing the people and code that move in.

## What "in production" means here

Not in the production application clusters. Even for Option A, the minimum is a **separate data science enclave** inside the production network and ISMS scope:

- its own OpenShift cluster (or hosted cluster of the production Hub, if production has one), never namespaces in an application cluster (APP.4.4.A15, USER.PM.C9),
- its own **read replica** of the production data, never the primary database (Kompendium CON.8 threat 2.8: errors in tests on originals damage integrity and availability).

A namespace in a production application cluster with direct access to the primary database is **not** a defensible design under the DevOps rules. It is not discussed further.

## Architecture

```mermaid
flowchart TB
  subgraph DEVNET[Developer network]
    VDI[D2 Data science VDI<br/>no clipboard out, no file transfer]
  end

  subgraph PRODNET[Production network - production ISMS scope]
    subgraph PAPPZ[Production application zone]
      APP[Production apps]
      PDB[(Primary databases)]
    end
    subgraph ENC[DS enclave zone - new VLAN]
      GW[Access gateway<br/>JIT grant, MFA]
      subgraph ENCC[Enclave cluster - OpenShift AI]
        WB[Workbenches<br/>confidential containers]
        DSP[Data science pipelines]
        MR[Model registry]
        GIT2[(Enclave Git<br/>no direct push out)]
        AL[Airlock out]
      end
      RR[(Read replica<br/>masked views per project)]
    end
    subgraph PS[Production serving]
      KS[KServe]
    end
  end

  subgraph DEVOPS[DevOps Environment]
    Q[(Quay)]
    GL[(GitLab)]
    BLD[Build + release gate]
  end

  VDI -- 443 --> GW --> WB
  PDB -- replication, one way --> RR
  WB -- SQL read-only<br/>masked views --> RR
  WB --> GIT2
  WB --> DSP --> MR
  MR --> AL
  GIT2 --> AL
  AL -- reviewed code, model --> GL
  GL --> BLD --> Q
  Q -- signed workbench and<br/>runtime images, signed model --> ENCC
  Q -- signed model release --> KS
```

The enclave runs the same OpenShift AI build as the Data Science cluster of Option B, with the same project model, images and admission rules ([DS-9](09-openshift-ai-platform.md#component-states-per-cluster)). Differences: confidential instead of plain Kata runtime, data through database connections to masked views instead of project buckets.

## Safeguards

### Data access

| Control | How | Ref |
|---------|-----|-----|
| No access to primary data | Read replica (streaming replication or CDC) in the enclave zone. Replication runs from production to the replica only | CON.8 threat 2.8; DS6 |
| Masked, project-bound views | One database role and schema per project. Views expose only approved columns; identifiers pseudonymised in the view (e.g. PostgreSQL Anonymizer, row-level security). The project role cannot read base tables | OPS.1.1.6.A11; PROD.TEST.A.10; APP.4.3.A3 |
| Just-in-time grant | Keycloak group per project with end date; database role valid until the same date. Created by a GitOps MR that data owner and DPO approved | ORP.4.A3; DS2 |
| Query audit | Database audit (e.g. pgaudit) of every statement by project roles, forwarded to SIEM. Alerts on volume anomalies (`SELECT *` on large views, many rows) | APP.4.3.A18; OPS.1.1.5.A3 |
| Resource limits on the replica | Statement timeout, connection limit and work memory per project role. The replica never feeds production reads | APP.4.3.A11; DS6 |

### Compute and code

| Control | How | Ref |
|---------|-----|-----|
| Separate enclave cluster | Own cluster, own VLAN, own control plane. No shared nodes with production apps | APP.4.4.A14–15 |
| Confidential containers | Workbenches and pipeline pods run as confidential containers (OpenShift sandboxed containers with Trustee attestation, on TDX/SEV-SNP bare metal). Decryption keys for project volumes are released only to attested pods. Check support status for the target version | SYS.1.6.A26; APP.4.4.A17 |
| Only signed images | Workbench, pipeline and runtime images come from DevOps Quay and are verified at admission. No image builds in the enclave | SYS.1.6.A6, A.12; P3, P4 |
| No runtime package install | Workbench images contain the approved package set. `pip`/`conda` point to nothing. New packages go through a DevOps MR and an image rebuild | CON.8.A6; PROD.DEV.G.1 |
| Pre-trained models | Only from Quay as signed ModelCar images, imported and scanned by the mirror zone (pickle scan, safetensors preferred) | OPS.1.1.4; PROD.DEV.G.3 |
| Session recording | tlog workbench image; API audit for `oc exec`; ACS process monitoring for kernel cells | OPS.1.1.5.A3, A11 |
| Egress | Enclave pods reach only the replica, enclave services and Quay. No route to production apps, the internet or the Developer network | NET.1.1.A4, A23 |

### Output and code back to development

| Control | How | Ref |
|---------|-----|-----|
| Enclave Git | Code written in the enclave is stored in an enclave Git, not pushed directly to DevOps GitLab. A direct push would be a new data path out of production | CON.9.A2 |
| Airlock | Code, aggregates and models leave only after an output check by a data steward (see [process](02-business-architecture.md#process-output-check-airlock)) | CON.9.A5; DS3 |
| Models to production | The model leaves through the airlock, is packaged and signed by the DevOps Build cluster, passes the release gate, and returns to production serving as a signed ModelCar. A model trained in the enclave is never served from the enclave | PROD.REL.1; PROD.DEV.I.3 |

### People and organisation

| Control | How | Ref |
|---------|-----|-----|
| Data scientists are production users | Production access process applies: need-to-know, confidentiality agreement, training | ORP.2, ORP.3, ORP.4 |
| Vetting | Background check for people with access to very-high-confidentiality data | OPS.1.1.6.A16 |
| Separation of duties | Data scientists have no production admin rights; production admins do no data science | ORP.1.A4; USER.PM.D.4 |
| Access only through VDI | DS4; screen watermark with user ID | SYS.2.1 |

### Availability of production

- Separate cluster and separate replica: a runaway training job cannot slow down production applications.
- Replica lag and load are monitored. A failing replica never fails over into production.
- GPU nodes are in the enclave cluster only.

## Compliance assessment

| Requirement | Assessment |
|-------------|------------|
| **OPS.1.1.6.A13 (S)** / **TR-03185 PROD.TEST.A.11** "test only in a dedicated test environment, separated from production" | **Not met by design.** Model development and evaluation are development and test activities. Must be justified, and the risk analysis must show equivalent protection. The enclave cluster makes the separation *technical* but not *organisational*: it is still production |
| **USER.PM.C9 (S)** separate development, build and test environments | Partly: enclave is separate from Dev/Build/Test of the DevOps Environment, but development and production share one domain |
| **OPS.1.1.6.A11 (B)** / **PROD.TEST.A.10** personal data at least pseudonymised | Met with masked views. The replica underneath still holds D3 data in the enclave zone |
| **CON.2.A1 (B)** DSGVO / SDM | DPIA required. Purpose limitation and minimisation enforced by views and grants |
| DevOps principle P2 and the [boundary to production](../07-compliance-mapping.md#grundschutz-modelling-a3) | Broken: production now runs development tooling and untrusted code. A new path from production back to development (airlock) is needed |
| Production ISMS | Must add the enclave to its *Informationsverbund*: APP.4.4, SYS.1.6, CON.8, OPS.1.1.6 and the DevOps controls now apply **inside production**. The production protection need (often A high) is inherited by the enclave |

## When Option A is acceptable

- The data cannot be pseudonymised or subset without losing the purpose, **and** cannot leave production for legal reasons (e.g. contractual data residency, very high confidentiality), **and**
- the production ISMS accepts the enclave into its scope and its certificate, **and**
- the ISB documents the deviation from OPS.1.1.6.A13 in the risk analysis.

Otherwise prefer [Option B](05-option-b-separated-environment.md). For training on the full data set, [B+](05-option-b-separated-environment.md#b-code-to-data-for-full-data-training) gives most of A's benefit with far less exposure.
