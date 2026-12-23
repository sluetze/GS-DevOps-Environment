# 8 Risk and decisions

TOGAF phases E to G. Grundschutz++ practices STM.3, STM.4 and RISK. This is a **draft for the ISB**. Management approves the residual risks.

## When a risk assessment is needed

```mermaid
flowchart TB
  A[Process or requirement] --> B{High protection need?}
  B -- yes --> R[Risk assessment]
  B -- no --> C{Asset or threat not<br/>covered by the catalog?}
  C -- yes --> R
  C -- no --> D{SOLLTE permanently<br/>not met?}
  D -- yes --> R
  D -- no --> OK[Package is enough]
  R --> K[Pick KANN controls or<br/>own requirements]
  K --> M{Residual risk<br/>acceptable?}
  M -- yes --> S[Management signs]
  M -- no --> K
```

All three reasons apply here: P1 to P5 have high needs (GC.7.2), containers and machine learning are not covered, and five SOLLTE controls are only partly met.

## Risks

F = frequency and I = impact, each 1 to 3. Risk = F × I. *Before* means with the normal package only. *After* adds the elevated controls and own requirements in the table.

| ID | Risk | Threat | Before | Added protection | After |
|----|------|--------|:------:|------------------|:-----:|
| R1 | The Hub is taken over, and with it every cluster | G 0.23, G 0.30 | 2×3 | ARCH.2.2.11, ARCH.2.2.12, ARCH.7.2, BER.4.1.2, KONF.7.3, K4 | 1×3 |
| R2 | A manipulated import or build reaches a release | G 0.21, G 0.39 | 2×3 | KONF.7.8, DEV.4.7, TEST.3.1.8, TEST.4.1.1, TEST.4.2, DET.3.8, K1 | 1×3 |
| R3 | Untrusted code escapes its container without Kata | G 0.28 | 2×3 | KONF.6.1.1, KONF.6.1.2, KONF.7.13, ARCH.2.3, REA.2.2, K2, node pools | 1×3 |
| R4 | A forged node joins a cluster, because there is no attestation | G 0.21, G 0.46 | 1×3 | KONF.2.9, one-time join token, admin zone for BMC, K5 | 1×2 |
| R5 | A person is re-identified, or data leaves the data zone | G 0.14, G 0.19 | 2×3 | ASST.3.5, ASST.3.7, DET.3.3, DET.4.6, KONF.6.15, KONF.6.16, M2, M7, M8 | 1×2 |
| R6 | A poisoned, unsafe or leaking model reaches production | G 0.39, G 0.46 | 2×3 | M3, M4, M5, M6, M9, TEST.4.2 | 1×2 |
| R7 | Updates wait for approval on production clusters | G 0.28 | 2×2 | DET.5.1.1, TEST.5.3, automatic staging, alert when a deadline passes | 1×2 |
| R8 | Malware on a node is not found by a file scanner | G 0.39 | 1×3 | KONF.7.3, KONF.7.4, DET.4.10, read-only nodes, signed images only | 1×2 |
| R9 | DNS requests between a pod and the cluster DNS are read or changed | G 0.15, G 0.43 | 1×2 | Traffic stays in the cluster network; encrypted between nodes where IPsec is on; TLS checks the server | 1×1 |
| R10 | A site is lost | G 0.1, G 0.8 | 2×3 | NOT.4.11, NOT.3.8, ARCH.8.3 | 1×2 |

R1, R2 and R3 keep the highest residual impact. Management must sign these three explicitly.

## Requirements we do not fully meet

| Control | What is missing | Why | Risk |
|---|---|---|---|
| KONF.8.1.1, KONF.8.2 | Automatic updates end at the staging Hub | An untested update could stop all builds, and TEST.4.1 asks for approval | R7 |
| KONF.7.1, KONF.7.2 | No on-access or full file scan on nodes | RHCOS nodes are immutable. Content is scanned at import, in Quay and at landing. | R8 |
| KONF.4.2.1 | No encrypted DNS between pod and cluster DNS | We found no supported OpenShift option for this hop | R9 |

ARCH.4.1.1 (dynamic network access control) is still open. It depends on the site's network access product.

## Decisions

| ID | Decision | Alternative | Reason |
|----|----------|-------------|--------|
| ADR-1 | One architecture and one supply chain for DevOps and data science | Two separate platforms | One set of evidence; models get the same release gate as software |
| ADR-2 | Hosted control planes on a separate Hub | Standalone clusters | Keeps admin and user networks apart |
| ADR-3 | User namespaces and node pools for untrusted code | Standalone cluster with Kata, control-plane nodes in the Admin network | Kata is not supported here. Change when Red Hat supports it on disconnected hosted clusters. |
| ADR-4 | Separate Data Science cluster with a pseudonymised subset | Work inside production | Keeps development out of production; fewer people see real data |
| ADR-5 | Generated requirements package in Git | Spreadsheet or ISMS tool only | BSI updates the catalog often; differences show up in a merge request |
| ADR-6 | Own requirements K1 to K9 and M1 to M9 | Wait for BSI | STM.2.1.6 requires own requirements for such gaps |
| ADR-7 | Keycloak as direct login for hosted clusters | OpenShift OAuth | Users never touch the control-plane network. Needs Dev Spaces 3.31 or later. |

## What changes compared with the 2023 edition

The [existing documents](../../README.md) stay valid for a certification on the 2023 edition.

| Topic | Edition 2023 | Grundschutz++ |
|---|---|---|
| Structure | Modules per asset | Controls inherited through target object categories |
| Protection need | normal, high, very high; per asset | normal, high; per business process |
| Obligation | Basic, standard, elevated | MUSS, SOLLTE, KANN |
| Status | yes, partly, no, not needed | yes or no |
| Containers, Kubernetes | SYS.1.6, APP.4.4 | Mostly missing, so K1 to K9 |
| Format | PDF | Machine-readable (OSCAL) |

| Date | Event |
|---|---|
| October 2026 | BSI-Standard 300-1 published |
| 1 January 2027 | Certification on Grundschutz++ possible |
| 30 November 2031 | Last day for the 2023 edition |

The dates and the summary of 300-1 come from secondary sources. We could not read the standard itself. Confirm both with BSI or the certification body before planning on them.

## Roadmap

```mermaid
flowchart LR
  W1[1 Agree<br/>scope, processes,<br/>protection needs] --> W2[2 Base<br/>networks, Hub,<br/>staging Hub, Keycloak, HSM]
  W2 --> W3[3 DevOps<br/>Services, Build, Test,<br/>release gate]
  W3 --> W4[4 Data Science<br/>landing, OpenShift AI,<br/>airlock]
  W4 --> W5[5 Prove<br/>site B, tests,<br/>internal audit]
  W5 --> W6[6 Certify]
```

## Open points

| Who | What |
|---|---|
| Management | Approve scope, protection needs and residual risks |
| ISB | Review `design.csv`; set the 80 values in `open-parameters.csv`; write the policies marked *process* |
| Red Hat, NVIDIA | Confirm GPUs on bare-metal hosted clusters **before buying hardware**. The [sandboxed containers documentation](https://docs.redhat.com/en/documentation/openshift_sandboxed_containers/1.13/plan-hcp_compatibility) says the GPU Operator is not compatible with hosted control planes. Fallback: a standalone Data Science cluster with its control-plane nodes in the Admin network. |
| Certification body | Accept K1 to K9 and M1 to M9; confirm the dates |
| DPO, works council | Data protection impact assessment; agreement on recordings and login analysis |
| Platform team | Send the gaps behind K1 to K9 and M1 to M9 to BSI (STM.2.1.6) |
