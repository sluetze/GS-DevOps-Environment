# GS-DevOps-Environment

Reference architecture for an **on-premises software development environment** built on Red Hat technology, designed so it can be certified against **BSI IT-Grundschutz** (Kompendium Edition 2023) and audited against **BSI TR-03185 Secure Software Lifecycle** (v1.1.1).

```mermaid
flowchart LR
  Dev([Developers]) --> RHDH[Red Hat Developer Hub]
  RHDH --> Git[(Git)]
  Git --> Build[Hermetic build<br/>OpenShift Pipelines + Chains]
  Build --> Sign[Trusted Artifact Signer]
  Sign --> Reg[(Quay)]
  Reg --> Test[Test cluster]
  Test --> Rel[Release]
  ACS[Advanced Cluster Security] -. scan / admit / detect .-> Build & Reg & Test
  TPA[Trusted Profile Analyzer] -. SBOM / VEX .-> Reg
```

## Documents

The documents follow the TOGAF ADM phases.

| # | Document | TOGAF phase | Contents |
|---|----------|-------------|----------|
| 0 | [Architecture Vision](docs/00-architecture-vision.md) | A | Scope, drivers, principles, constraints |
| 1 | [System Context](docs/01-system-context.md) | A | Context diagram, actors, external systems |
| 2 | [Business Architecture](docs/02-business-architecture.md) | B | Roles, separation of duties, SDLC value stream |
| 3 | [Application Architecture](docs/03-application-architecture.md) | C | Building blocks, components, supply-chain flow |
| 4 | [Technology Architecture](docs/04-technology-architecture.md) | D | Hub and hosted clusters, deployment, hardening |
| 5 | [Network Architecture](docs/05-network-architecture.md) | D | Admin, User and Developer networks, flows, firewall rules |
| 5b | [OpenShift Network Layout](docs/05b-openshift-network-layout.md) | D | Ingress controllers, Hub and hosted cluster networks, HCP connectivity |
| 6 | [Security Architecture](docs/06-security-architecture.md) | cross-cutting | Trust boundaries, IAM, keys, logging, threats |
| 7 | [Compliance Mapping](docs/07-compliance-mapping.md) | Requirements Mgmt | Grundschutz modelling, TR-03185 → control → evidence |
| 8 | [Roadmap & Decisions](docs/08-roadmap-and-decisions.md) | E/F | Work packages, ADRs, open points |
| 9 | [Risk Analysis](docs/09-risk-analysis.md) | Requirements Mgmt | BSI 200-3 analysis for HCP, Sigstore, Hub |
| 10 | [Policies](docs/10-policies.md) | Governance | Key policy settings: logging, keys, backup/DR, patching, hardening, import |

## Additional architecture: data science with production data

[`docs/data-science/`](docs/data-science/README.md) extends this architecture for data science projects that need production data. It compares **Option A** (work in a safeguarded enclave inside production) with **Option B** (a separate Data Science cluster that receives a minimised, pseudonymised subset) and recommends B with a controlled code-to-data extension. All rules of this architecture apply there unchanged.

## Architecture on Grundschutz++

[`docs/gspp/`](docs/gspp/README.md) describes DevOps and data science as **one** platform, with requirements from the new **Grundschutz++** catalog. The documents above follow the 2023 edition and stay unchanged.

Working papers for the audit are in [`compliance/`](compliance): the Grundschutz-Check (`grundschutz-check.csv`) and the TR-03185 evidence list (`tr-03185-evidence.csv`).

## Sources

- BSI IT-Grundschutz-Kompendium, Edition 2023
- BSI TR-03185 Secure Software Lifecycle v1.1.1 and its audit spreadsheet (*Anforderungstabelle-Prüfspezifikation v1.0*)
