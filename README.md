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
| 4 | [Technology Architecture](docs/04-technology-architecture.md) | D | Clusters, network zones, deployment |
| 5 | [Security Architecture](docs/05-security-architecture.md) | cross-cutting | Trust boundaries, IAM, keys, logging, threats |
| 6 | [Compliance Mapping](docs/06-compliance-mapping.md) | Requirements Mgmt | Grundschutz modelling, TR-03185 → control → evidence |
| 7 | [Roadmap & Decisions](docs/07-roadmap-and-decisions.md) | E/F | Work packages, ADRs, open points |

## Sources

- BSI IT-Grundschutz-Kompendium, Edition 2023
- BSI TR-03185 Secure Software Lifecycle v1.1.1 and its audit spreadsheet (*Anforderungstabelle-Prüfspezifikation v1.0*)
