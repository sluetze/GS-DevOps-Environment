# Data Science Architecture: working with production data

An **additional architecture** on top of the [DevOps Environment](../../README.md), built around **Red Hat OpenShift AI** as the platform for data science development. Data science projects need production data. This architecture compares two ways to provide it and recommends one.

| Option | Idea |
|--------|------|
| **A** | Data science work happens **inside production**, in a safeguarded enclave next to the production data. |
| **B** | Data science work happens in a **separate environment** that receives a **minimised, pseudonymised subset** of production data. |

**Every rule of the DevOps architecture applies unchanged** (principles P1–P9, network separation, GitOps, signing, admission control, IAM, logging, policies). This set of documents adds only what is new: production data, data protection, and ML-specific artifacts such as datasets and models.

**Recommendation: Option B**, extended by a controlled *code-to-data* job (B+) for the rare case where a model must be trained on the full production data set. Option A conflicts with OPS.1.1.6.A13, USER.PM.C9 and PROD.TEST.A.11, puts untrusted code next to production data, and moves the DevOps controls into the production scope. See [Option comparison](06-options-comparison.md).

```mermaid
flowchart LR
  subgraph PROD[Production - own ISMS scope]
    PDB[(Production data)]
    AENC[Option A:<br/>DS enclave in production]
    PDP[Option B:<br/>Data provisioning<br/>minimise + pseudonymise]
  end
  subgraph DEVOPS[DevOps Environment - this certificate scope]
    DSC[Option B:<br/>Data science cluster]
    SC[Supply chain<br/>GitLab, Pipelines, Quay, TAS, TPA]
  end
  PDB -- read replica,<br/>masked views --> AENC
  PDB --> PDP
  PDP == signed, pseudonymised subset<br/>one-way push ==> DSC
  DSC -- code, models --> SC
  SC == signed model release ==> PROD
```

## Documents

| # | Document | TOGAF phase | Contents |
|---|----------|-------------|----------|
| DS-0 | [Architecture Vision](00-architecture-vision.md) | A | Drivers, scope, inherited and new principles, stakeholders |
| DS-1 | [System Context](01-system-context.md) | A | Context diagram, actors, interfaces |
| DS-2 | [Business Architecture](02-business-architecture.md) | B | Roles, separation of duties, data science lifecycle, data access and export processes |
| DS-3 | [Data Architecture](03-data-architecture.md) | C (data) | Data classes, UML data model, dataset lifecycle, pseudonymisation and subsetting |
| DS-4 | [Option A: in production](04-option-a-in-production.md) | C/D | Enclave architecture and safeguards |
| DS-5 | [Option B: separated environment](05-option-b-separated-environment.md) | C/D | Data science cluster, provisioning pipeline, network, B+ code-to-data |
| DS-6 | [Option comparison and decision](06-options-comparison.md) | E | Criteria, ADRs, gap analysis, work packages |
| DS-7 | [Compliance Mapping](07-compliance-mapping.md) | Requirements Mgmt | Protection needs, modelling, Grundschutz and TR-03185 per option |
| DS-8 | [Risk Analysis](08-risk-analysis.md) | Requirements Mgmt | BSI 200-3 analysis for data science and ML threats, per option |
| DS-9 | [OpenShift AI Platform](09-openshift-ai-platform.md) | C/D | OpenShift AI components per cluster, project model, workbenches, pipelines, training, model registry, serving, identity, disconnected install, hardening |

## Red Hat products added

OpenShift AI is the core. [DS-9](09-openshift-ai-platform.md) describes how it is cut per cluster and hardened.

| Product | Used for |
|---------|----------|
| **Red Hat OpenShift AI** (self-managed, disconnected) | Workbenches (JupyterLab, code-server), data science pipelines, model registry, distributed training (Kueue, Ray, Training Operator), model serving (KServe, vLLM), TrustyAI (bias and drift) |
| **OpenShift sandboxed containers** | Kata isolation for workbenches; confidential containers with **Red Hat build of Trustee** attestation for the enclave in Option A and the B+ job |
| **OpenShift Data Foundation** (object storage) | Encrypted, per-project S3 buckets for datasets, models and experiment artifacts |
| Existing: RHDH, ACS, ACM, Quay, TAS, TPA, Pipelines, GitOps, Keycloak | Unchanged roles, extended to models and datasets |

The [session-recording workbench image](https://github.com/sluetze/gs-devops-environment/pull/2) (tlog in OpenShift AI workbenches) is the default workbench image in both options.
