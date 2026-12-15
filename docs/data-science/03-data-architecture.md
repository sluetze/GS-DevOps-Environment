# DS-3 Data Architecture

TOGAF Phase C (data). The same data model and data classes apply to both options. The options differ in **where** each class may exist.

## Data classes

| Class | Content | Personal data (DSGVO)? | Typical C / I / A |
|-------|---------|------------------------|-------------------|
| **D0 Synthetic** | Generated from a model of the production data, or hand-made | No, if generation is checked against re-identification | normal / normal / normal |
| **D1 Anonymised** | Aggregated, generalised; k-anonymity (k ≥ 10) and l-diversity checked | No | normal–high / high / normal |
| **D2 Pseudonymised subset** | Selected columns and rows; direct identifiers replaced by keyed pseudonyms; quasi-identifiers generalised | **Yes** (Art. 4(5) DSGVO) | high / high / normal |
| **D3 Raw production data** | As stored in production | Yes | high–very high / high / high |
| **M Model** | Trained weights, tokenizer, preprocessing | May leak training data (memorisation, membership inference) | inherits the class of its training data, at least D1 |
| **K Pseudonymisation key** | Secret per project for keyed hashing | Enables re-identification | very high / very high / high |

## Where each class may exist

| Zone | Option A | Option B |
|------|----------|----------|
| Production data stores | D3 | D3 |
| Data science enclave in production | D2 via masked views (D3 underneath on the read replica) | does not exist |
| Provisioning zone (production side) | does not exist | D3 in, D2/D1/D0 out; K stays here |
| Data science cluster (DevOps Environment) | does not exist | D0, D1, D2, M |
| Development, Test clusters | D0 only | D0 only (unchanged: *test data synthetic or anonymised only*) |
| GitLab, Quay, TPA | Code, signed M (after airlock) | Code, signed M (after airlock) |
| Workstations, VDI clients | nothing (screen only) | nothing (screen only) |

**K never leaves the production side** in either option. Without K a data scientist cannot reverse a pseudonym or link two projects.

## Data model (UML class diagram)

```mermaid
classDiagram
  direction LR
  class DSProject {
    id
    purpose
    legalBasis
    dpiaRef
    endDate
    dataClassMax
  }
  class DataRequest {
    sourceSystem
    columns[]
    rowFilter
    sampleSpec
    pseudoProfile
    expiry
  }
  class Approval {
    role
    approver
    timestamp
    mrRef
  }
  class Dataset {
    name
    dataClass
    owner
  }
  class DatasetVersion {
    digest
    rowCount
    createdAt
    expiresAt
    signature
  }
  class Transformation {
    type
    parameters
    toolVersion
  }
  class PseudoKey {
    keyId
    hsmRef
    rotatedAt
  }
  class Model {
    name
    useCase
  }
  class ModelVersion {
    ociDigest
    mlBom
    provenance
    signature
    dataClass
  }
  class ExportRequest {
    content
    recipient
    checker
    decision
  }
  DSProject "1" --> "*" DataRequest
  DataRequest "1" --> "2..*" Approval : data owner + DPO
  DataRequest "1" --> "0..1" Dataset : results in
  Dataset "1" --> "*" DatasetVersion
  DatasetVersion "1" --> "*" Transformation : lineage
  Transformation "*" --> "0..1" PseudoKey : uses
  DSProject "1" --> "*" Model
  Model "1" --> "*" ModelVersion
  ModelVersion "*" --> "1..*" DatasetVersion : trained on
  DSProject "1" --> "*" ExportRequest
  ExportRequest "0..1" --> "0..1" ModelVersion : releases
```

- `DataRequest`, `Approval` and grants are YAML in Git (P1). `DatasetVersion` and `ModelVersion` metadata live in the OpenShift AI model registry and a data catalogue. Their signatures and provenance are in TAS/Rekor and TPA.
- `ModelVersion → DatasetVersion` gives the lineage auditors and the EU AI Act (Art. 10, 11) ask for: which data, which transformation, which code, which image.
- A data catalogue (tool slot, e.g. OpenMetadata) holds the column-level classification of production sources. Data requests are validated against it.

## Dataset lifecycle (UML state machine)

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> Approved: data owner + DPO approve
  Requested --> Rejected
  Approved --> Provisioning
  Provisioning --> Quarantine: subset, pseudonymise,<br/>re-identification check
  Quarantine --> Failed: k-check or scan fails
  Quarantine --> Available: signed + transferred
  Available --> Available: new version
  Available --> Expired: end date reached<br/>or project closed
  Available --> Revoked: purpose withdrawn,<br/>incident, DPO order
  Expired --> Deleted: crypto-erase bucket key,<br/>delete PVCs and backups
  Revoked --> Deleted
  Failed --> [*]
  Rejected --> [*]
  Deleted --> [*]: deletion report
```

## Subsetting and pseudonymisation

Applies to Option B (provisioning pipeline) and to the masked views of Option A. Profiles are versioned code in the provisioning repository and reviewed like any code (CON.8.A10).

| Step | Technique | Why |
|------|-----------|-----|
| Column projection | Only columns in the approved request | Data minimisation (DS1) |
| Row selection | Time window, filter, stratified sample (default ≤ 10 % or a fixed size) | Subset still representative, smaller blast radius |
| Direct identifiers | Keyed hash, HMAC-SHA-256 with a **per-project** key K from the production vault/HSM (CON.1) | Pseudonyms are stable inside one project for joins, but cannot be linked across projects |
| Quasi-identifiers | Generalisation (birth date → year, postcode → 3 digits), top/bottom coding | Lowers re-identification risk |
| Free text | Dropped by default; NER-based redaction only with DPO approval | Free text is the most common leak |
| Special categories (Art. 9 DSGVO) | Excluded unless the DPIA allows them | Higher legal bar |
| Re-identification check | k-anonymity and l-diversity report on the quasi-identifiers; fail below the profile's threshold | Evidence for OPS.1.1.6.A11 "at least pseudonymised" and for the DPIA |
| Manifest | Row count, schema, digest per file, profile version, request ID; signed | Integrity and lineage (DS5) |

Tool slot: a pseudonymisation and anonymisation engine (e.g. ARX, or the PostgreSQL Anonymizer extension for views). It goes through the [tool requirements catalogue](../03-application-architecture.md#tool-requirements-catalogue) and gets a selection record.

## Storage and encryption

| Data | Store | Encryption | Deletion |
|------|-------|------------|----------|
| Dataset versions | ODF object bucket per project (Option B) or read replica schema per project (Option A) | ODF encryption with a per-bucket key from the secret store (KMS) | Delete bucket key (crypto-erase) and bucket; backups age out within the backup retention |
| Workbench home and scratch | PVC per user and project | ODF encryption | Deleted with the project namespace |
| Feature store | Feast (OpenShift AI) offline store in the project bucket; no shared online store across projects | as above | as above |
| Models, experiments | Project bucket, model registry | as above | Model kept only after airlock release |
| Pseudonymisation key K | Production vault/HSM | HSM | Destroyed at project end → pseudonyms become unlinkable |

Backups of data science buckets are **not** made by default. A dataset can be provisioned again from production. This keeps copies of D2 data to a minimum (CON.3 exception, documented). Models and code are backed up as usual.
