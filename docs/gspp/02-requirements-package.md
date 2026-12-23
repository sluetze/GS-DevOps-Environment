# 2 Requirements package

Grundschutz++ practice STM. The package (*Anforderungspaket*) replaces the module model of the 2023 edition. It is **generated**, so it can be rebuilt when BSI updates the catalog.

```mermaid
classDiagram
  direction LR
  class BusinessProcess {
    protection need C, I, A
  }
  class Asset {
    owner
    inherited protection need
  }
  class TargetObjectCategory {
    parent
  }
  class Control {
    label
    verb: MUSS / SOLLTE / KANN
    level: normal-SdT / erhöht
    parameters
  }
  class SupplementaryRequirement
  class DesignDecision {
    treatment
    document
    implemented: yes / no
  }
  BusinessProcess "1..*" --> "1..*" Asset : uses
  Asset "*" --> "1..*" TargetObjectCategory : STM.2.1.3
  TargetObjectCategory --> TargetObjectCategory : inherits, STM.2.1.4.1
  Control "*" --> "0..*" TargetObjectCategory : applies to
  Asset "*" --> "*" SupplementaryRequirement : STM.2.1.6
  Control "1" --> "1" DesignDecision
  SupplementaryRequirement "1" --> "1" DesignDecision
```

## Files

Everything is in [`compliance/gspp/`](../../compliance/gspp).

| Input, maintained by hand | Output of `build.py` |
|---|---|
| `processes.csv`, `assets.csv` | `asset-model.csv`: 32 assets with inherited protection needs and categories |
| `design.csv`: how each control is treated | `requirements-package.csv`: all 1,014 controls with assets, treatment and document |
| `parameters.csv`: proposed values (STM.5.1) | `open-parameters.csv`: values still to be set |

## Result

Catalog version 2026-12-18.

| Verb | Total | Design | Partial | Process | Site | Open | Not applicable | Pool |
|------|------:|-------:|--------:|--------:|-----:|-----:|---------------:|-----:|
| MUSS | 150 | 24 | 0 | 121 | 5 | 0 | 0 | 0 |
| SOLLTE | 637 | 292 | 5 | 209 | 58 | 1 | 72 | 0 |
| KANN | 227 | 61 | 0 | 0 | 0 | 0 | 21 | 145 |
| **All** | **1,014** | **377** | **5** | **330** | **63** | **1** | **93** | **145** |

| Treatment | Meaning |
|---|---|
| Design | This architecture says how. |
| Partial | Permanently not fully met. Needs a [risk assessment](08-risk-and-decisions.md#requirements-we-do-not-fully-meet). |
| Process | A rule or activity that the ISB or another role must write and run |
| Site | Supplied by the site |
| Open | No decision yet |
| Not applicable | The domain has no such object, for example no e-mail, WLAN, telephony or cloud service |
| Pool | Optional control, not selected |

- **MUSS** allows no exception and no risk acceptance.
- **SOLLTE** that is permanently unmet needs a risk assessment.
- **KANN** exists only at the *erhöht* level and is optional. It is the pool from which the risk assessment picks extra protection. This design picks 61.
- *Implemented* is `no` everywhere, because nothing is built yet. UMS.1.1 knows only yes or no.

## How platform parts are modelled

| Asset | Category | Consequence |
|---|---|---|
| OpenShift clusters, VDI | Virtualisierungslösungen | BSI names container platforms here. This brings ARCH.7.3: development and test may not share hosts with productive systems. |
| Cluster nodes, HSM, firewalls | Hostsysteme | All IT-system controls apply, including KONF.2 to KONF.9 |
| Tools with a web UI, OpenShift AI | Webanwendungen | Inherits web server and application controls |
| Keycloak, AD | Verzeichnisdienste | Emergency account (BER.3.19) |
| OpenShift Data Foundation | Dateiserver | Access rights on shared storage |
| Code, data sets, models, logs | Daten | Owner, class, expiry, deletion |
| Import uplink, landing link, delivery | Externe Netzanschlüsse | P-A-P, content inspection, phishing-resistant login |

## Supplementary requirements

Grundschutz++ has no controls specific to Kubernetes or machine learning. BSI's [draft mapping](https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek/tree/main/control_layer/Mappings/IT-GS2023-zu-GSpp) finds no counterpart for 15 of 21 requirements in APP.4.4 and 22 of 26 in SYS.1.6. The mapping is marked as incomplete, but the gap is real enough to act on. STM.2.1.6 says to add own requirements in this case and send them to BSI.

**Containers and Kubernetes** (taken from the 2023 edition)

| ID | Requirement | 2023 origin | Realised by |
|----|-------------|-------------|-------------|
| K1 | Clusters SHOULD run only signed images from the internal registry, referenced by digest. | SYS.1.6.A6, A12 | Signature policy, ACS admission |
| K2 | Workloads SHOULD run without root, in their own user namespace, with no host access. | APP.4.4.A4 | `restricted-v3` SCC |
| K3 | Workloads SHOULD NOT receive an API token they do not need. | APP.4.4.A9 | No automount, ACS policy |
| K4 | Control planes SHOULD NOT share nodes or networks with workloads. | APP.4.4.A14 | Hosted control planes on the Hub |
| K5 | Only known nodes SHOULD join a cluster. | APP.4.4.A17 | One-time ignition token, secure boot, TPM; no attestation (R4) |
| K6 | The cluster state SHOULD be encrypted and backed up. | APP.4.4.A5, A20 | etcd encryption, OADP |
| K7 | Cluster settings SHOULD be audited automatically. | APP.4.4.A13 | Compliance Operator, GitOps drift |
| K8 | Operators SHOULD come only from the curated catalog, with rights limited to their task. | APP.4.4.A16 | Mirrored catalog, RBAC review |
| K9 | Pods and images SHOULD be renewed regularly. | APP.4.4.A21, SYS.1.6.A14 | Descheduler, weekly rebuild |

**Data sets and models** (new)

| ID | Requirement | Threat | Realised by |
|----|-------------|--------|-------------|
| M1 | Each data set version SHOULD have an owner, class, purpose, digest, signature and expiry date. | Uncontrolled copies | [Manifest](06-data-science.md#data-set-life-cycle) |
| M2 | Data SHOULD pass a re-identification check before hand-over. | Re-identification | k-anonymity check in production |
| M3 | Models SHOULD be stored only in formats that run no code when loaded. | Code execution | Safetensors or ONNX; pickle refused |
| M4 | Each model SHOULD be traceable to data, code and image. | Unknown origin | Model registry, ML-BOM |
| M5 | Training data SHOULD be checked for quality and manipulation. | Poisoning | Schema and distribution checks, evaluation gate |
| M6 | Models SHOULD be tested for memorised training data before release. | Data leak through the model | Membership-inference test |
| M7 | Results SHOULD leave the data zone only after a check by a second person. | Exfiltration | Airlock |
| M8 | Projects SHOULD NOT share a GPU at the same time. | Side channels, leftover memory | Whole GPU or MIG partition per project |
| M9 | Models in production SHOULD be watched for drift and bias. | Silent failure | TrustyAI metrics, retraining trigger |

M9 is an obligation on the production operator and is part of the release contract (E3).

## Rebuild

```bash
curl -LO "https://raw.githubusercontent.com/BSI-Bund/Stand-der-Technik-Bibliothek/main/control_layer/Grundschutz%2B%2B/Grundschutz%2B%2B-resolved_catalog.json"
python3 compliance/gspp/build.py Grundschutz++-resolved_catalog.json          # write
python3 compliance/gspp/build.py Grundschutz++-resolved_catalog.json --check  # verify, for CI
```

The check fails if a document cites a control that the catalog does not contain.
