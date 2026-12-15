# DS-1 System Context

The **Data Science Environment** is treated as one system. Its location differs per option, its context does not.

```mermaid
flowchart TB
  subgraph people[Actors]
    DS([Data scientist])
    MLE([ML engineer])
    DO([Data owner])
    DPO([Data protection officer])
    STW([Data steward /<br/>output checker])
    OPS([Platform admin])
  end

  SYS[["<b>Data Science Environment</b><br/>OpenShift AI<br/>(Option A: enclave in production<br/>Option B: cluster in DevOps Environment)"]]

  subgraph prod[Production - own ISMS scope]
    PAPP[Production applications]
    PDB[(Production databases<br/>event streams, files)]
    PSRV[Production model serving]
  end

  subgraph devops[DevOps Environment]
    GIT[(GitLab)]
    BLD[Build cluster]
    Q[(Quay)]
    TAS[TAS / TPA]
    MIR[Mirror zone<br/>packages, base images,<br/>pre-trained models]
  end

  subgraph ext[Shared services]
    KC[(Keycloak / AD)]
    SIEM[(SIEM)]
    VDI[VDI for data science access]
    TICK[(Ticket system)]
  end

  DS -- notebooks, experiments --> SYS
  MLE -- training pipelines --> SYS
  DO -- approves data requests --> TICK
  DPO -- approves DPIA, purpose --> TICK
  STW -- checks exports --> SYS
  OPS -- GitOps --> SYS

  PDB -- data, per option --> SYS
  SYS -- code, reviewed exports --> GIT
  BLD -- signed workbench and<br/>training images --> Q
  Q -- images --> SYS
  SYS -- model artifacts --> BLD
  Q -- signed model release --> PSRV
  MIR -- curated packages and models --> Q
  SYS -- authenticate --> KC
  SYS -- audit, data access logs --> SIEM
  DS & MLE & STW -- browser only --> VDI --> SYS
  TICK -- approved grants --> SYS
```

## Interfaces

| Interface | Direction | Protocol | Protection |
|-----------|-----------|----------|------------|
| Production data | in | A: SQL to read replica in the enclave. B: S3 push of signed dataset packages | A: read-only role, masked views. B: pseudonymised before transfer, signed, one-way |
| GitLab | out | HTTPS (git) | Push hook strips notebook outputs and scans for data; reviewed merge |
| Quay | in | OCI pull | Signed images only (ACS admission, signature policy) |
| Model release | out | OCI (ModelCar image) via Build cluster and release gate | Signed, SBOM + ML-BOM, Conforma policy |
| Keycloak | out | OIDC | MFA; project groups with expiry |
| SIEM | out | Syslog-TLS / HTTPS | Audit logs, data access logs, session recordings |
| Ticket system | in | API / GitOps MR | Data requests and approvals become an MR that grants access |
| VDI | in | HTTPS from VDI pool only | No clipboard out, no file transfer, watermark |

Compared with the DevOps context, two things are new: **production data flows into a development-type system**, and the **DPO and data owner** become approvers. Everything else reuses existing interfaces.
