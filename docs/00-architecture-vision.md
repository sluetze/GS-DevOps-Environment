# 0 Architecture Vision

## Goal

Provide one on-premises platform where software is **developed, built, tested and released**. The platform must:

- run on Red Hat OpenShift in the organisation's own data centres, with no runtime dependency on the public internet,
- be certifiable under **ISO 27001 auf Basis von IT-Grundschutz**,
- produce the evidence an auditor needs for **TR-03185**, both as a *user* of software tools (`USER.*`) and as a *producer* of software (`PROD.*`).

## Scope

| In scope | Out of scope |
|----------|--------------|
| Developer portal, workspaces, source control, CI/CD, registries, signing, SBOM/VEX, security scanning | The production environment that runs the released software |
| Platform operations: IAM, logging, backup, patching, monitoring | Physical data-centre security (INF.*), modelled by the site ISMS |
| Process controls the platform enforces or evidences | Organisation-wide ISMS (ISMS.1, ORP.1–5) beyond interfaces |

## Stakeholders and concerns

| Stakeholder | Concern |
|-------------|---------|
| ISB (Information Security Officer) | Certifiability, risk, evidence |
| Developers | Fast self-service, low friction |
| Platform team (IT-Betrieb) | Operability, patching, availability |
| Product owner (Fachverantwortliche) | Release approval, test sign-off |
| Auditor | Traceable controls, reproducible evidence |

## Architecture principles

| # | Principle | Rationale (source) |
|---|-----------|--------------------|
| P1 | **Everything as code, applied by GitOps** | Traceability and change control (PROD.PM.A.11, OPS.1.1.3) |
| P2 | **Separate environments**: services, build, dev, test as separate clusters | USER.PM.C9, OPS.1.1.6.A13 |
| P2a | **Control planes apart from workloads**: Hosted Control Planes on a Hub in the Admin network | APP.4.4.A14–A15, NET.1.1.A21 |
| P2b | **Three separated networks**: Admin, User (workloads), Developer | NET.1.1.A4, A.21, SYS.1.6.A5 |
| P3 | **Hermetic, reproducible builds from VCS only** | PROD.DEV.I.3, PROD.DEV.I.4 |
| P4 | **Sign and attest every artifact; verify before use** | PROD.REL.1, PROD.DEV.G.2 |
| P5 | **SBOM for every release; continuous vulnerability matching** | PROD.DEV.L.2, PROD.FIX.A.4 |
| P6 | **Central identity, MFA, least privilege, four-eyes on change** | ORP.4, USER.PM.C10, CON.8.A10 |
| P7 | **Air-gapped by default; curated mirrors for all external content** | CON.8.A6, USER.INST.2 |
| P8 | **Policy as code; non-compliant workloads are refused at admission** | APP.4.4.A13, SYS.1.6.A13 |
| P9 | **Prefer supported Red Hat components and their hardening profiles** | APP.6.A3, CON.8.A17 |

## Constraints

- On-premises only; disconnected installation of OpenShift.
- Workload clusters run on Hosted Control Planes (multicluster engine) on bare-metal workers.
- Protection needs (*Schutzbedarf*): all clusters and networks are at least **high**. Integrity of the Hub, Services, Build and keys is **very high**. See [Compliance Mapping](07-compliance-mapping.md#protection-needs-a2). This means *H* requirements apply.
- Certification baseline: Kompendium Edition 2023. BSI starts certification under Grundschutz++ (BSI-Standard 300-1) on 1 January 2027. Plan a re-mapping (see [Roadmap](08-roadmap-and-decisions.md)).
