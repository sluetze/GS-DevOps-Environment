# 6 Data science

Business process P3. Grundschutz++ practices ASST, DET.3.3 and DET.4.6, plus requirements M1 to M9.

## Idea

Production pseudonymises a small subset and pushes it into a separate Data Science cluster. People work only there. Code and models go back through the same supply chain as software.

```mermaid
flowchart LR
  subgraph PROD[Production - outside]
    DB[(Raw data D3)] --> PS[Select columns and rows,<br/>pseudonymise, check,<br/>sign]
    SRV[Model serving]
  end
  subgraph DSC[Data Science cluster]
    LAND[Landing service<br/>verify, scan]
    BKT[(Project bucket<br/>own key, end date)]
    WB[Workbenches]
    TR[Training<br/>Kueue, GPUs]
    MR[(Model registry)]
    AIR[Airlock]
  end
  subgraph SUP[Shared supply chain]
    GIT[GitLab]
    BLD[Build]
    REL[Release signer]
    Q[(Quay)]
  end
  PS == X2 ==> LAND --> BKT --> WB & TR
  TR --> MR --> AIR
  WB --> AIR
  AIR -- code --> GIT --> BLD
  AIR -- model --> BLD --> Q
  REL -- sign --> Q == X3 ==> SRV
```

## Data classes

| Class | Content | Allowed in | Controls |
|---|---|---|---|
| D0 | Synthetic | Everywhere | TEST.3.1.4 |
| D1 | Anonymised | Everywhere | ASST.3.8 |
| D2 | Pseudonymised subset, still personal data | Data Science cluster only | ASST.3.7, ASST.3.11 |
| D3 | Raw production data | Production only | ASST.3.10 |

A model has the class of its training data until test M6 shows that it does not reveal that data. The pseudonymisation key is unique per project and never leaves production, so projects cannot link their data.

## Data set life cycle

```mermaid
stateDiagram-v2
  [*] --> Requested: purpose, columns,<br/>filter, end date
  Requested --> Rejected: data owner or DPO declines
  Requested --> Approved: data owner and DPO approve
  Approved --> Prepared: production pseudonymises,<br/>re-identification check, signature
  Prepared --> Quarantine: pushed over X2
  Quarantine --> Rejected: signature, digest or scan fails
  Quarantine --> Available: checks pass
  Available --> Expired: end date or project end
  Available --> Revoked: incident or DPO order
  Expired --> Deleted: key destroyed,<br/>volumes and grants removed
  Revoked --> Deleted
  Deleted --> [*]: deletion report
  Rejected --> [*]
```

The request is a file in Git, so approval, reason and history come for free (BER.4.2, BER.4.3). The **manifest** of each version holds owner, class, purpose, request number, digests, profile version, signature and expiry date (M1).

Data sets are **not backed up**. They can be requested again, and fewer copies make deletion reliable. NOT.4.3 and NOT.4.4 are met for code, models and metadata.

## Project isolation

```mermaid
classDiagram
  direction LR
  class Project {
    purpose
    data class
    end date
  }
  class Namespace
  class Group {
    from Keycloak
    end date
  }
  class Bucket {
    own encryption key
    read-only data
  }
  class NodePool {
    only this project if D2
  }
  class LocalQueue {
    GPU quota
  }
  class Workbench {
    approved image digest
    user namespace
  }
  class PipelineServer
  class NetworkPolicy {
    default deny
  }
  Project "1" *-- "1" Namespace
  Project "1" *-- "1..2" Group
  Project "1" *-- "1" Bucket
  Project "1" *-- "0..1" NodePool
  Namespace "1" *-- "*" Workbench
  Namespace "1" *-- "0..1" PipelineServer
  Namespace "1" *-- "1" LocalQueue
  Namespace "1" *-- "1..*" NetworkPolicy
```

GitOps creates all of this after approval. Users cannot create projects or add members in the OpenShift AI dashboard.

| Topic | Rule | Controls |
|---|---|---|
| Access | Only through a VDI browser. Clipboard, file transfer and printing are off. | KONF.6.15, KONF.6.16 |
| Workbench images | Built in the Build cluster with [recorded terminals](../../scratch/session-recording-workbench/README.md) | KONF.7.10, DET.3.2.2 |
| Packages | Dependency proxy only | DEV.4.2, KONF.7.11 |
| GPU | Whole GPU or MIG partition per project; quota through Kueue | M8, KONF.15.2 |
| Data access | Every read and write on a bucket is logged. Canary records reveal leaks. | DET.3.3, ASST.3.5, DET.4.6 |

## Airlock

Reports, notebooks, code and models leave only through the airlock (M7).

```mermaid
sequenceDiagram
  actor DS as Data scientist
  participant A as Airlock
  actor ST as Data steward
  participant G as GitLab
  participant B as Build cluster
  actor O as Product owner

  DS->>A: Export request with reason and recipient
  A->>A: Remove notebook output, find identifiers,<br/>small groups, unsafe model formats
  A->>A: Models: membership-inference test
  A-->>ST: Findings
  ST->>A: Approve (never own project)
  A->>G: Code and reports
  A->>B: Model with digests of data, code and image
  B->>B: Package as OCI image, SBOM and ML-BOM
  O->>G: Approve release
  Note over B,O: Same release gate as software (chapter 5)
```

Notebook kernels are not recorded by the terminal recording. ACS process events and the airlock cover that gap.

## Training on the full data

If the subset is not enough, the **code goes to the data**: the reviewed and signed training image runs as a batch job in production, with no interactive access and no network. Only the model and its metrics return through X2. Production runs a released product here, so development stays out of production (ARCH.2.2.8). The data owner approves each run.
