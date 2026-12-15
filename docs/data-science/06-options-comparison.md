# DS-6 Option Comparison and Decision

TOGAF Phase E: options, trade-offs, decision, gap analysis and work packages.

## Comparison

Rating: ++ strong, + good, o neutral, – weak, –– blocking or near-blocking.

| Criterion | A: in production (enclave) | B: separated, subset | B+: B plus code-to-data |
|-----------|:--------------------------:|:--------------------:|:-----------------------:|
| Fit with OPS.1.1.6.A13 / PROD.TEST.A.11 (separate test from production) | –– deviation, needs risk acceptance | ++ | ++ released job, not development |
| Fit with USER.PM.C9 and DevOps principle P2 | – | ++ | ++ |
| OPS.1.1.6.A11 / PROD.TEST.A.10 (pseudonymised test data) | + masked views | ++ pseudonymised before leaving production | ++ |
| DSGVO: minimisation, purpose binding | + | ++ | + full data in the job, but no human sees it |
| Exposure of raw production data to people | – D3 in the enclave replica, visible through mistakes in views | ++ never | ++ never |
| Risk to production integrity and availability | – shared domain, replica load | ++ none | + controlled batch load |
| Attack surface added to production | –– workbenches, libraries, Git, GPUs in production | ++ provisioning zone only | + plus job zone |
| Data freshness and completeness | ++ live | o snapshot, subset | + full data for final run |
| Model quality | ++ | + enough for most cases | ++ |
| Fit with existing DevOps controls (reuse) | – must rebuild them inside production scope | ++ fifth hosted cluster | ++ |
| Certification effort | –– two scopes change; production ISMS adds CON.8, OPS.1.1.6, APP.4.4 for the enclave | + DevOps scope grows by one cluster and two zones | + |
| Operating cost | – second OpenShift AI stack in production | + | o plus job zone with GPUs |
| Time to first project | o | + | o |

## Decision

| ID | Decision | Alternatives | Reason |
|----|----------|--------------|--------|
| ADR-DS-01 | **Option B** is the standard for data science projects that use production data | A: enclave in production | Keeps development and test out of production (OPS.1.1.6.A13, USER.PM.C9), keeps raw data in production (DS1), reuses all DevOps controls |
| ADR-DS-02 | **B+ code-to-data** jobs for full-data training, by exception, with data owner approval per run | Larger subsets; Option A | Best model quality without interactive production access |
| ADR-DS-03 | Option A only when data may not leave production in any form, and only as a separate enclave cluster with read replica | Namespace in production app cluster (rejected) | Some data (e.g. under contractual residency or very high confidentiality) cannot be provisioned at all |
| ADR-DS-04 | Data Science cluster as fifth hosted cluster on the Hub with its own HCP node pool C | Share pool B; standalone cluster | APP.4.4.A14; confidential data plus untrusted code fits neither existing pool |
| ADR-DS-05 | Pseudonymisation on the production side with a per-project key that never leaves production | Pseudonymise in the DS cluster; global key | DSGVO Art. 25; no linkage across projects; K stays with data owner |
| ADR-DS-06 | Airlock with four-eyes output check for all exports, including code and models | Trust the data scientist; automated checks only | CON.9.A5; models and notebooks leak data |
| ADR-DS-07 | Models are released as signed OCI ModelCar images through the existing release gate | Copy model files to serving | Reuses TAS, TPA, Conforma, admission control (PROD.REL.1) |
| ADR-DS-08 | Only safetensors or ONNX model formats cross the airlock and the mirror zone; pickle-based formats are refused | Scan pickle files | Pickle runs code on load (OPS.1.1.4) |
| ADR-DS-09 | No backups of data science datasets; re-provision instead | Back up buckets | Fewer copies of D2 data; deletion becomes simple (CON.6) |
| ADR-DS-10 | **Red Hat OpenShift AI** is the data science platform; only the components a cluster needs are `Managed` | Plain JupyterHub, Kubeflow upstream, Dev Spaces for notebooks | Supported, disconnected, integrated with KServe, Kueue, model registry and ModelCar; fits P9 and the tool requirements catalogue |
| ADR-DS-11 | Data science projects are created by GitOps only, never by self-service in the dashboard | Dashboard self-service | Project = approved data request (DS2); RBAC and bucket bound to the approval |

## Gap analysis (baseline → target, Option B + B+)

| Area | Baseline (DevOps Environment) | Target | Gap → work package |
|------|-------------------------------|--------|--------------------|
| Clusters | Hub + Services, Build, Dev, Test | + Data Science cluster, HCP pool C, GPU pool | WP-DS1 |
| Network | U1–U4, D1 | + U5, D2 VDI; P-DP in production; F12–F15 | WP-DS2 |
| Platform | Dev Spaces, RHDH | + OpenShift AI, Kata for workbenches, ODF in DS cluster | WP-DS1 |
| Data handling | Test data synthetic or anonymised only | + data request, provisioning, pseudonymisation, landing verification, expiry | WP-DS3 (with production operations) |
| Governance | Release approval by PO | + data owner, DPO, data steward roles; DPIA template; airlock | WP-DS4 |
| Supply chain | Images, SBOM, provenance | + models as ModelCar, ML-BOM, model format rules, pre-trained model import with scanning | WP-DS5 |
| Logging | API, node, container, bastion | + workbench session recording, landing and airlock records, provisioning records | WP-DS1 |
| ISMS documents | Docs 00–10, GS-Check, TR-03185 working paper | + DS-0 … DS-8; new rows in the GS-Check; DPIA; works council agreement for DS recordings | WP-DS6 |
| B+ | – | Job zone in production (confidential containers, GPUs) | WP-DS7 (optional, after pilot) |

## Work packages

```mermaid
gantt
  dateFormat YYYY-MM
  axisFormat %m/%y
  section Governance
  WP-DS4 Roles, DPIA template, data request + airlock process :g1, 2027-06, 2M
  WP-DS6 ISMS update, GS-Check rows, works council         :g2, after g1, 2M
  section Platform
  WP-DS1 DS cluster, HCP pool C, OpenShift AI (DS-9), Kata, ODF  :p1, 2027-07, 2M
  WP-DS2 Zones U5, D2 VDI, P-DP, flows F12-F15            :p2, 2027-07, 2M
  WP-DS5 ModelCar release, ML-BOM, model import rules      :p3, after p1, 1M
  section Production side
  WP-DS3 Provisioning pipeline, pseudonymisation, keys    :d1, after p2, 2M
  section Pilot
  Pilot project end to end, incl. deletion                 :x1, after d1, 2M
  WP-DS7 B+ job zone (optional)                           :x2, after x1, 2M
```

Dates are placeholders. They assume the DevOps Environment platform work packages are finished (see [Roadmap](../08-roadmap-and-decisions.md)).

## Open points

- **DPO:** legal basis for using production personal data for model development (Art. 6(4) compatibility test, or Art. 6(1)(f) / sector law); DPIA template.
- **Data owner and production ISMS:** agree to run the provisioning zone P-DP (and for B+ the job zone) in the production scope.
- **ISB:** sign off protection needs of the Data Science cluster and risks D1–D12.
- Select the pseudonymisation engine, data catalogue and VDI product (tool selection records).
- Check hardware for confidential containers (TDX or SEV-SNP) if B+ or Option A is used, and the support status of confidential containers on bare metal for the target OpenShift version.
- Works council agreement covering session recording in workbenches.
- EU AI Act classification per use case.
