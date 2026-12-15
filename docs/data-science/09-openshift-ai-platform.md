# DS-9 OpenShift AI Platform Architecture

**Red Hat OpenShift AI** (self-managed, 3.x, disconnected) is the platform for data science development in every option. This document describes how it is built, cut and hardened so that it fits the DevOps rules. [DS-4](04-option-a-in-production.md) and [DS-5](05-option-b-separated-environment.md) say *where* it runs; this document says *what* runs and *how*.

Component names and their support status change between minor releases. Check every choice below against the *Supported Configurations* and release notes of the version that is installed. Upgrades go through the staging Hub first, like every other operator (USER.TESTREL, OPS.1.1.3).

## Building blocks

| ABB (what) | OpenShift AI component (SBB) | Used for |
|------------|------------------------------|----------|
| Self-service portal for data science | **Dashboard** | Projects, workbenches, pipelines, model registry, serving, in one UI |
| Interactive workspace | **Workbenches** (JupyterLab, code-server) | Exploration, feature engineering, notebook development |
| Workflow orchestration | **AI pipelines** (Kubeflow Pipelines v2 on Argo Workflows, one pipeline server per project) | Repeatable data preparation, training, evaluation |
| Batch queuing and GPU sharing | **Red Hat build of Kueue** | Fair share and quotas for GPUs and CPUs across projects |
| Distributed training | **Ray** (KubeRay) and **Kubeflow Trainer** | Multi-node and multi-GPU training |
| Experiment and model metadata | **Model registry** (+ PostgreSQL) | Model versions, metrics, lineage to dataset digests |
| Feature management | **Feature store** (Feast) | Reusable features per project |
| Model serving | **KServe** (raw deployment), runtimes vLLM, OpenVINO Model Server; models as **OCI ModelCar** images | Evaluation endpoints (DS cluster), production inference (production) |
| Model monitoring and guardrails | **TrustyAI** (bias, drift; guardrails for LLMs) | Fairness and drift metrics, LLM input/output checks |
| Generative AI (optional) | Llama Stack, model catalog | Only if a project builds LLM or RAG applications |
| Hardware | **Hardware profiles**, Node Feature Discovery, NVIDIA GPU Operator | GPU selection per workbench and job |
| Identity | Central authentication with **external OIDC** (Keycloak) | Same identity as all other tools (ADR-10) |

## Operator and component view

OpenShift AI is installed by the `rhods-operator` from the mirrored Red Hat catalog. Two custom resources configure it: `DSCInitialization` (platform-wide settings, monitoring, trusted CA bundle) and `DataScienceCluster` (which components are `Managed` or `Removed`). Both are in Git and applied by GitOps (P1). Everything a cluster does not need is `Removed`, to keep the attack surface small (APP.6.A5, SYS.1.6.A15).

```mermaid
flowchart TB
  subgraph OLM[Operators from mirrored catalog]
    RHODS[rhods-operator]
    NFD[Node Feature Discovery]
    GPU[NVIDIA GPU Operator]
    KUE[Red Hat build of Kueue]
    CM[cert-manager]
    OSC[Sandboxed containers<br/>Kata / confidential]
  end
  subgraph CR[GitOps-managed configuration]
    DSCI[DSCInitialization<br/>trusted CA, monitoring]
    DSC[DataScienceCluster<br/>component states]
    DASH[Dashboard config<br/>feature flags, images]
    HWP[Hardware profiles]
  end
  subgraph APPS[redhat-ods-applications]
    D[Dashboard]
    NC[Notebook controller]
    DSPO[Pipelines operator]
    MRO[Model registry operator]
    KS[KServe controller]
    TAI[TrustyAI operator]
    RAY[KubeRay / Trainer]
    FEAST[Feast operator]
  end
  RHODS --> DSCI & DSC
  DSC --> D & NC & DSPO & MRO & KS & TAI & RAY & FEAST
  DASH --> D
  HWP --> NC & KS
  NFD --> GPU
  KUE -. quotas .-> NC & RAY & DSPO
  OSC -. RuntimeClass .-> NC
```

### Component states per cluster

| Component | DS cluster (Option B) | Enclave (Option A) | B+ job zone (production) | Production serving | Build cluster |
|-----------|:---:|:---:|:---:|:---:|:---:|
| Dashboard | Managed | Managed | Removed | Removed | – |
| Workbenches | Managed | Managed | Removed | Removed | – |
| AI pipelines | Managed | Managed | Managed (runs only) | Removed | – |
| Kueue integration | Managed | Managed | Managed | Removed | – |
| Ray, Trainer | Managed | Managed | Managed | Removed | – |
| Model registry | Managed | Managed | Removed | Removed | – |
| Feature store | Managed | Managed | Removed | as needed | – |
| KServe | Managed (evaluation only) | Managed (evaluation only) | Removed | **Managed** | – |
| TrustyAI | Managed | Managed | Removed | **Managed** | – |
| Llama Stack, model catalog | Removed unless a GenAI project is approved | Removed | Removed | as needed | – |

The Build cluster does not run OpenShift AI. It builds workbench, runtime and ModelCar images with OpenShift Pipelines, as for any other software.

## Deployment across the environment (Option B + B+)

```mermaid
flowchart LR
  subgraph DEVOPS[DevOps Environment]
    subgraph DSC[Data Science cluster - U5]
      DASH[Dashboard]
      WB[Workbenches<br/>Kata]
      PL[Pipeline server<br/>per project]
      RT[Ray / Trainer<br/>GPU pool, Kueue]
      MR[(Model registry)]
      KSE[KServe<br/>evaluation only]
      FS[Feast]
    end
    subgraph BLD[Build cluster]
      IMG[Build workbench,<br/>runtime, ModelCar images]
    end
    Q[(Quay)]
  end
  subgraph PROD[Production]
    subgraph JZ[B+ job zone]
      PLJ[Pipeline runs<br/>confidential containers]
    end
    subgraph SRV[Serving cluster]
      KSP[KServe + vLLM]
      TAIP[TrustyAI]
    end
  end
  IMG --> Q
  Q -- signed images --> WB & PL & RT & PLJ
  Q -- signed ModelCar --> KSP
  MR -. lineage .-> IMG
  KSP --> TAIP
```

## Data science project model

A *data science project* in OpenShift AI is a namespace. Here, a project is **created only by GitOps** from the RHDH software template "data science project" after the data request is approved ([DS-2](02-business-architecture.md#process-data-access-request)). Users cannot create projects themselves: the `self-provisioner` role is removed and project creation in the dashboard is off.

```mermaid
classDiagram
  direction LR
  class Namespace {
    labels: opendatahub.io/dashboard
    labels: ds.project-id, data-class, expiry
  }
  class RoleBinding {
    group from Keycloak
    role: edit or view
  }
  class Notebook {
    image digest
    runtimeClassName: kata
    hardware profile
  }
  class DataSciencePipelinesApplication {
    artifact store: project bucket
    database: per project
  }
  class LocalQueue {
    clusterQueue
  }
  class ObjectBucketClaim {
    bucket per project
    own encryption key
  }
  class Connection {
    S3 secret for project bucket
  }
  class InferenceService {
    storageUri oci://
    auth required
  }
  class NetworkPolicy {
    default deny
  }
  class ResourceQuota
  Namespace "1" *-- "*" RoleBinding
  Namespace "1" *-- "*" Notebook
  Namespace "1" *-- "0..1" DataSciencePipelinesApplication
  Namespace "1" *-- "1" LocalQueue
  Namespace "1" *-- "1" ObjectBucketClaim
  Namespace "1" *-- "1..*" Connection
  Namespace "1" *-- "*" InferenceService
  Namespace "1" *-- "1..*" NetworkPolicy
  Namespace "1" *-- "1" ResourceQuota
  Connection --> ObjectBucketClaim
  Notebook --> Connection
  DataSciencePipelinesApplication --> ObjectBucketClaim
```

| Object | Set by | Rule |
|--------|--------|------|
| Namespace labels `data-class`, `expiry` | Template, GitOps | Admission refuses data mounts of a higher class; expiry job deletes the namespace |
| RoleBindings | GitOps from the approved request | Keycloak group per project and role, with end date. Dashboard project sharing is off: users cannot add members |
| Connection | GitOps | Only to the project's own bucket. Users cannot create connections to other endpoints (and egress would block them) |
| Pipeline server | GitOps | Own database and the project bucket as artifact store; no shared pipeline server |
| LocalQueue | GitOps | Bound to the ClusterQueue of the project's cohort; GPU quota per project |
| NetworkPolicy | GitOps | Default deny; allow dashboard and OAuth proxy, pipeline server, project bucket, dependency proxy |

## Workbenches

```mermaid
sequenceDiagram
  autonumber
  actor DS as Data scientist (D2 VDI)
  participant DB as Dashboard
  participant API as Kubernetes API
  participant ADM as Admission<br/>(ACS, ValidatingAdmissionPolicy)
  participant N as Node (Kata VM)
  participant Q as Quay
  participant S3 as Project bucket

  DS->>DB: Start workbench (OIDC login, MFA)
  DB->>API: Create Notebook CR (approved image, hardware profile)
  API->>ADM: Validate
  ADM->>ADM: Image from approved list, signed digest?<br/>runtimeClassName kata?<br/>no SHELL / TLOG / LD_PRELOAD override?<br/>project not expired?
  ADM-->>API: Allow
  API->>N: Schedule pod in Kata VM
  N->>Q: Pull image by digest, verify signature
  N->>S3: Mount connection (project bucket only)
  DS->>N: Work in browser, terminals recorded (tlog)
  Note over DB,N: Idle workbenches stop after the culler timeout
```

| Topic | Setting | Ref |
|-------|---------|-----|
| Images | Only custom images built in the Build cluster from Red Hat workbench images, with the session-recording layer ([PR 2](https://github.com/sluetze/gs-devops-environment/pull/2)). Default images are hidden; custom image import in the dashboard is off for users | SYS.1.6.A6, A.12; P3 |
| Package installs | `pip`, `conda` and `uv` point to the dependency proxy only (index URL baked into the image; egress firewall blocks the rest) | CON.8.A6; PROD.DEV.G.1 |
| Isolation | `runtimeClassName: kata` enforced by admission for every Notebook pod. Confidential runtime in Option A | SYS.1.6.A26 |
| Resources | Hardware profiles define CPU, memory and GPU sizes; Kueue admits GPU workbenches | APP.4.4.A11 |
| Idle culling | On, e.g. 4 h. Stopped workbenches keep their PVC until the project expires | DS7 |
| Downloads | The VDI blocks file transfer and clipboard out. JupyterLab download is not a control on its own; the VDI is | DS4 |
| Git | Workbenches have no write token for GitLab. Code leaves through the airlock ([DS-2](02-business-architecture.md#process-output-check-airlock)). `nbstripout` runs in the airlock check | DS3 |
| Recording | Terminals recorded by tlog; kernel cells covered by ACS process monitoring | OPS.1.1.5.A3 |

## Pipelines and training

```mermaid
sequenceDiagram
  autonumber
  actor MLE as ML engineer
  participant G as GitLab
  participant PS as Pipeline server (project)
  participant K as Kueue
  participant TR as Trainer / Ray (GPU pool)
  participant S3 as Project bucket
  participant MR as Model registry

  MLE->>G: Pipeline source (KFP SDK) reviewed and merged
  G-->>PS: Compiled pipeline uploaded by CI service account
  MLE->>PS: Start run with dataset version (digest)
  PS->>K: Submit steps / training job to LocalQueue
  K->>TR: Admit when GPU quota free
  TR->>S3: Read dataset, verify digest against manifest
  TR->>S3: Write model, metrics
  PS->>MR: Register model version<br/>(commit, image digests, dataset digest, params)
```

- **Pipelines from Git only.** Users can run pipelines but not upload pipeline definitions; uploads come from a CI service account after review (P1, CON.8.A10). Ad-hoc runs from notebooks (Elyra) are allowed for exploration but cannot register models.
- **Every step image is a signed digest** from Quay. Admission refuses others (P4).
- **Lineage:** each model version in the registry records Git commit, pipeline version, image digests, dataset digests and hyperparameters. This is the input for the ML-BOM and the SLSA provenance of the ModelCar (PROD.DEV.L.1–2).
- **Kueue:** one ClusterQueue per cohort (e.g. per department), LocalQueue per project, ResourceFlavors per GPU type. Production-critical retraining can get a higher priority class. No project can take the whole GPU pool (APP.4.4.A11).
- **B+:** the same compiled pipeline runs in the production job zone, but there it is started by the release pipeline, not by a person.

## Model registry

- One registry instance per environment (DS cluster; enclave in Option A). Its PostgreSQL database is an APP.4.3 target object: TLS, backup, restricted access.
- Registry access follows project RBAC. A project sees only its own registered models.
- The registry is the **development** record. The **release** record is Quay (signed ModelCar), Rekor and TPA (SBOM, ML-BOM). Production serving never pulls from the registry, only from Quay by digest.

## Model serving

| Setting | DS cluster | Production serving |
|---------|-----------|---------------------|
| Mode | KServe raw deployment | KServe raw deployment |
| Model source | `oci://` ModelCar from Quay, or project bucket for evaluation | **only** `oci://` ModelCar, signed release, by digest |
| Runtimes | Approved runtime images only (vLLM, OpenVINO); custom runtimes off | Same |
| Endpoint | Internal, token authentication, reachable from the project only | Token authentication; exposed per application need |
| Monitoring | TrustyAI metrics for evaluation | TrustyAI bias and drift; alerts to SIEM; guardrails for LLMs |

Evaluation endpoints in the DS cluster never get production traffic. Production serving runs in production's own cluster and is outside the DevOps scope, as before.

## Identity and access

- OpenShift AI uses **central authentication with an external OIDC provider** (Keycloak), matching ADR-10 (direct external OIDC on hosted clusters). Verify on the target version during the pilot, as already listed for Dev Spaces and Developer Hub.
- Groups from Keycloak: `rhoai-admins` (platform team, admin realm only), `rhoai-users` (may log in), `ds-<project>-edit`, `ds-<project>-view`. Project groups carry an end date.
- Dashboard admin settings (images, hardware profiles, serving runtimes) are changed only by GitOps, not in the UI.

## Disconnected installation and updates

| Topic | Rule | Ref |
|-------|------|-----|
| Mirror | `oc-mirror` ImageSetConfiguration with `rhods-operator` and its dependencies (Kueue, cert-manager, NFD, GPU Operator, sandboxed containers), workbench and runtime images, through the [import pipeline](../10-policies.md#import-and-malware-scanning) | USER.INST.2; P7 |
| Pre-trained models | Imported as ModelCar images through the mirror zone: signature or checksum, malware scan, format check (safetensors/ONNX only, ADR-DS-08), licence check | OPS.1.1.4; PROD.DEV.G.3 |
| Python packages | Through the dependency proxy, with the same import rules | CON.8.A6 |
| Channel | Stable or EUS channel matching the OpenShift EUS version; manual install plan approval | OPS.1.1.3.A15 |
| Upgrade order | Staging Hub → DS cluster → production serving | USER.TESTREL |
| Image freshness | Workbench and runtime images rebuilt when the Red Hat base image is fixed (7-day rule for critical CVEs) | SYS.1.6.A14 |

## Detection

ACS policies added for OpenShift AI namespaces:

| Policy | Action |
|--------|--------|
| Image not from approved workbench/runtime list | Block at admission |
| Notebook pod without Kata runtime class | Block at admission |
| Network tools (`curl`, `wget`, `nc`, `scp`) run in a workbench | Alert |
| Crypto-miner process patterns on GPU nodes | Alert, scale to zero |
| Large reads from a project bucket outside a pipeline run | Alert (from ODF / S3 access logs in SIEM) |
| `oc exec` into a pipeline or serving pod | Alert |

## Mapping to Grundschutz and TR-03185

| Control area | OpenShift AI implementation | Grundschutz | TR-03185 |
|--------------|-----------------------------|-------------|----------|
| Only needed components | `DataScienceCluster` per cluster role, rest `Removed` | APP.6.A5; SYS.1.6.A15 | USER.INST |
| Configuration as code | DSCI, DSC, dashboard config, hardware profiles, projects in Git | OPS.1.1.3; APP.4.4.A2 | USER.PATCH |
| Approved images only | Custom images from Build cluster, admission check | SYS.1.6.A6, A.12 | PROD.DEV.G.2; USER.PM.C4 |
| Project isolation | Namespace, NetworkPolicy, bucket, pipeline server, queue per project | APP.4.4.A1, A7 | USER.PM.C9 |
| Workload isolation | Kata / confidential containers | SYS.1.6.A26 | USER.PM.C10 |
| Identity | External OIDC, MFA, project groups with expiry | ORP.4.A18, A21 | USER.PM.D.4 |
| Lineage and inventory | Model registry metadata → ML-BOM, provenance | CON.8.A10 | PROD.DEV.L.1–2 |
| Release | ModelCar, TAS signature, Conforma | CON.8.A8 | PROD.REL.1 |
| Monitoring | TrustyAI, ACS policies, logs | OPS.1.1.5; DER.1 | PROD.FIX.A.4 |
| Plug-ins and extensions | Extensions in code-server from the internal Open VSX allow-list; JupyterLab extensions only in the image | APP.6.A11 | USER.PM.C4 |

New target objects for the [modelling](07-compliance-mapping.md#modelling-additions-a3): OpenShift AI (APP.6, APP.3.1), model registry and pipeline databases (APP.4.3), GPU nodes (SYS.1.1, SYS.1.3).
