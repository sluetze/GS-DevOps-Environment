# DS-0 Architecture Vision

## Goal

Let data science teams build analyses and machine-learning models on **real production data**, without weakening the certifiability of the DevOps Environment (IT-Grundschutz, TR-03185) and in line with data protection law (DSGVO, BDSG).

## Business drivers

| Driver | Consequence |
|--------|-------------|
| Models trained on synthetic data alone often miss real distributions, edge cases and drift | Some access to production data is needed |
| Production data contains personal data and business secrets | Confidentiality is *high* or *very high*; DSGVO applies |
| Production must stay available and correct | Data science must never write to, or starve, production systems |
| Models become part of released software | Models are artifacts and follow the same supply chain as code (TR-03185 PROD.*) |

## Inherited from the DevOps architecture

All [principles P1–P9](../00-architecture-vision.md#architecture-principles) apply. How they read for data science:

| # | Principle | Data science reading |
|---|-----------|----------------------|
| P1 | Everything as code, GitOps | Notebooks, pipelines, feature definitions, dataset requests and access grants are in Git |
| P2 | Separate environments | Data science gets its own cluster (Option B), or its own enclave cluster (Option A). Never shared with Dev, Test or a production application cluster |
| P2a/b | Control planes apart; separated networks | Hosted control plane on the Hub (Option B); own VLAN and access zone in both options |
| P3 | Hermetic builds from VCS | Workbench images, training images and serving images are built by the Build cluster. No `pip install` from inside a workbench at runtime except through the dependency proxy |
| P4 | Sign and verify | Datasets, models and training images are signed; admission control checks the signatures |
| P5 | SBOM | Every model release carries an SBOM and an ML-BOM (CycloneDX) with dataset references |
| P6 | Central identity, MFA, least privilege, four-eyes | Plus purpose-bound and time-limited access to data |
| P7 | Air-gapped, curated mirrors | Also for pre-trained models, Python/R/conda packages and their scans |
| P8 | Policy as code | Admission refuses workbenches without the approved image, without a project label, or with a data mount that the project is not approved for |
| P9 | Supported Red Hat components | Red Hat OpenShift AI, sandboxed and confidential containers, ODF |

## New principles

| # | Principle | Rationale (source) |
|---|-----------|--------------------|
| DS1 | **Least data**: synthetic > anonymised > pseudonymised > raw. Raw personal data never leaves production. | DSGVO Art. 5(1)(c), Art. 25; OPS.1.1.6.A11; PROD.TEST.A.10 |
| DS2 | **Purpose binding**: every access belongs to a registered project with purpose, legal basis, data owner approval and an expiry date | DSGVO Art. 5(1)(b), Art. 6(4); CON.2.A1 |
| DS3 | **Data leaves only through the airlock**: results, models and code leave a data zone only after an output check by a second person | CON.9.A2, A.5; Five Safes model ("safe outputs") |
| DS4 | **Data never reaches endpoints**: access only through VDI and browser-based workbenches; no download, no clipboard out | CON.9, SYS.2.1, NET.1.1.A5 |
| DS5 | **Datasets and models are artifacts**: versioned, checksummed, signed, with lineage back to the source query | PROD.DEV.L.1–2, PROD.REL.1, CON.8.A10 |
| DS6 | **Production integrity first**: no write access to production data, no shared capacity with production applications | Kompendium CON.8 threat 2.8; OPS.1.1.6.A13 |
| DS7 | **Everything expires**: datasets, buckets, grants and workbenches have an end date; deletion leaves evidence | CON.6.A1, A.12; DSGVO Art. 5(1)(e) |
| DS8 | **ML threats need a risk analysis**: the Kompendium has no ML module, so poisoning, model inversion, membership inference and unsafe model formats are covered by BSI 200-3 | BSI 200-3; [DS-8](08-risk-analysis.md) |

## Scope and assumptions

| In scope | Out of scope |
|----------|--------------|
| Data science workspaces, pipelines, experiment tracking, model registry, model packaging | The production applications and their data stores (own ISMS scope) |
| The data path from production to data science, and the model path back | Business decisions taken with model results |
| Data protection controls the platform enforces or evidences | The DPIA itself (owned by the data owner with the DPO); the platform supplies inputs |

Assumptions:

- Production runs on OpenShift in its own network and its own ISMS scope, as the DevOps architecture already states ([boundary to production](../07-compliance-mapping.md#grundschutz-modelling-a3)).
- Production data includes personal data (customers, employees) and business secrets. Typical protection need: **C high to very high, I high, A high**.
- Whether a model is a high-risk AI system under the EU AI Act (Regulation (EU) 2024/1689) is decided per project. If it is, Art. 10 (data governance) adds requirements that Option B supports by design (lineage, documented data preparation, bias checks).

## Stakeholders and concerns

| Stakeholder | Concern |
|-------------|---------|
| Data scientist | Representative data, fast iteration, GPUs |
| ML engineer | Reproducible training, path to production serving |
| Data owner (*Fachverantwortliche* of the production data) | Who sees which data, for what, until when |
| Data protection officer (DPO) | Legal basis, DPIA, pseudonymisation, deletion |
| Works council | Employee data and monitoring of data scientists (session recording) |
| Production operations | Stability and integrity of production |
| ISB | Certifiability of both scopes; risk |
| Auditor | Evidence that controls work for every data access |
