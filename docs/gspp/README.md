# DevOps and Data Science architecture on Grundschutz++

One on-premises Red Hat platform for software teams and data scientists. The requirements come from the BSI **Anwenderkatalog Grundschutz++**, not from the 2023 Kompendium.

**Status: design proposal.** Nothing is built. Protection needs, selected controls and risks need approval.

```mermaid
flowchart LR
  CAT[(BSI catalog<br/>1,014 controls)] --> PKG[Requirements package]
  PROC[5 business processes] --> AST[32 assets] --> PKG
  PKG --> ARC[Architecture]
  OWN[18 own requirements<br/>containers and ML] --> ARC
  RISK[10 risks] --> ARC
  ARC --> EV[Evidence]
```

## The platform in one picture

```mermaid
flowchart LR
  DEV([Developers]) --> WS[Dev Spaces]
  DS([Data scientists]) --> VDI[VDI] --> AI[OpenShift AI<br/>own cluster]
  NET((Internet)) --> IMP[Import zone] --> REG
  PD[(Production data)] -- pseudonymised,<br/>signed --> AI
  WS --> GIT[GitLab]
  AI -- airlock --> GIT
  AI -- airlock --> BLD
  GIT --> BLD[Hermetic build] --> REG[(Quay)] --> TEST[Test]
  TEST --> GATE{Release gate}
  GATE -- signed software<br/>and models --> PROD[Production]
  HUB[Hub in the Admin network] -. controls .-> WS & AI & BLD & TEST
```

## Documents

| # | Document | TOGAF phase | Question it answers |
|---|----------|-------------|---------------------|
| 1 | [Context and protection needs](01-context-and-protection-needs.md) | A, B | What is in scope, and how important is it? |
| 2 | [Requirements package](02-requirements-package.md) | Requirements management | Which controls apply, and where do they come from? |
| 3 | [Platform](03-platform.md) | C, D | Which clusters and products, and how are they hardened? |
| 4 | [Network](04-network.md) | D | Which zones and flows exist? |
| 5 | [DevOps](05-devops.md) | B, C | How does code become a signed release? |
| 6 | [Data science](06-data-science.md) | B, C | How does production data become a released model? |
| 7 | [Security operations](07-operations-security.md) | D, G | Identity, keys, detection, recovery |
| 8 | [Risk and decisions](08-risk-and-decisions.md) | E, F, G | What remains open or risky, and what comes next? |

The control-by-control list is in [`compliance/gspp/`](../../compliance/gspp).

## Source and licence

Control IDs and titles in `compliance/gspp/` come from the [Stand-der-Technik-Bibliothek](https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek) of the BSI, catalog version 2026-12-18, commit `6d4a2b8`, licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). We selected them and added our own columns. The files derived from the catalog are available under the same licence. The control texts are not copied, so read them in the catalog.
