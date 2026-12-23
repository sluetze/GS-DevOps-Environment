# 1 Context and protection needs

TOGAF phases A and B. Grundschutz++ practices GC and STM.1.

## Goal

One on-premises platform with two value streams: teams **develop and release software**, and data scientists **build models on production-derived data**. Both use the same supply chain, identity, detection and evidence.

## System context

```mermaid
flowchart LR
  subgraph people[People]
    DEV([Developer / tester])
    DS([Data scientist / ML engineer])
    OWN([Product owner / data owner])
    ADM([Platform admin])
    ISB([ISB / DPO / auditor])
  end

  SYS[["<b>DevOps and Data Science Platform</b><br/>information domain<br/>OpenShift on premises"]]

  subgraph ext[Outside the information domain]
    SRC[Import sources<br/>vendors, open source]
    PDATA[(Production data<br/>and pseudonymisation)]
    PROD[Production and customers]
    SOC[SIEM / SOC]
    TKT[Ticket system]
    HR[HR and identity source]
    REP([Vulnerability reporters])
  end

  DEV --> SYS
  DS --> SYS
  OWN -- approve releases and data --> SYS
  ADM -- change via Git --> SYS
  ISB -- read evidence --> SYS

  SRC -- E1 checked import --> SYS
  PDATA -- E2 signed, pseudonymised data --> SYS
  SYS -- E3 signed software and models --> PROD
  SYS -- E4 security events --> SOC
  SYS -- E5 change records --> TKT
  HR -- E6 joiners, movers, leavers --> SYS
  REP -- E7 reports --> SYS
```

E1 to E7 are the external interfaces (STM.1.2). Production is outside the domain. It hands over data that it has already pseudonymised, and it pulls signed releases.

| In the information domain | Provided by the site, by written reference | Outside |
|---|---|---|
| Hub, hosted clusters, tools, networks, HSM, VDI, import zone | Rooms, AD, DNS, NTP, PKI, client management, HR, awareness, crisis organisation | Production, customers, SOC, internet |

The site's part still counts for certification. The scope (GC.6.1) must either include it or point to a valid certificate.

## Business processes and protection needs

Grundschutz++ rates **business processes**, with only two levels: *normal* and *high* (GC.7.1.2). Assets inherit the highest rating of the processes that use them.

| ID | Process | C | I | A | Reason |
|----|---------|---|---|---|--------|
| P1 | Develop and release software | high | high | normal | Source code is a trade secret. A manipulated release reaches every customer. |
| P2 | Operate the platform and its keys | high | high | high | Controls all other processes |
| P3 | Data science with production-derived data | high | high | normal | Pseudonymised data is still personal data |
| P4 | Import external content | normal | high | normal | Public content, but malware would reach every build |
| P5 | Handle vulnerabilities and ship updates | high | high | high | Fixes must ship even during an outage |

Every process has at least one *high* rating, so every process needs a risk assessment (GC.7.2). See [Risk and decisions](08-risk-and-decisions.md). Management approves these ratings.

## Stakeholders and obligations

| Stakeholder (GC.4) | Concern |
|---|---|
| Developers, data scientists | Self-service, good data, GPUs |
| Product owner, data owner | What is released; who sees which data and until when |
| Platform team | Few moving parts, safe updates |
| ISB, DPO, works council | Evidence, legal basis, limits on staff monitoring |
| Production, customers | Trustworthy software and models |

| Obligation (GC.3.1.1) | Effect on the design |
|---|---|
| GDPR, BDSG | Purpose, minimisation, deletion date and a data protection impact assessment for P3 |
| EU AI Act | Classify each use case; keep data and model lineage |
| BSI TR-03185 | Added to the package as an external obligation (STM.2.1.7) |

## Roles

```mermaid
flowchart LR
  subgraph create[Create]
    A1[Developer]
    A2[Data scientist<br/>ML engineer]
  end
  subgraph check[Check]
    B1[Reviewer]
    B2[Tester]
    B3[Data steward]
  end
  subgraph approve[Approve]
    C1[Product owner]
    C2[Data owner + DPO]
  end
  subgraph run[Operate]
    D1[Hub admin]
    D2[Workload admin]
    D3[Key custodians]
  end
  ISB[ISB<br/>reads evidence only]
  A1 --> B1 --> B2 --> C1
  C2 --> A2 --> B3 --> C1
  ISB -.-> check & approve & run
```

Nobody holds two roles in the same chain (PERS.2.3, PERS.2.3.4). Hub admins and workload admins are different people (PERS.2.3.2). The ISB does not administer anything (PERS.2.3.3).

## Principles

| # | Principle | Controls |
|---|-----------|----------|
| 1 | Everything is code. Only GitOps changes a cluster. | TEST.1.3, KONF.2.1.1, KONF.2.5.1 |
| 2 | Every artifact, data set and model is signed and checked before use. | TEST.3.1.3, DEV.4.4, KONF.7.10 |
| 3 | External content enters through one import zone. | DEV.4.2, ARCH.2.2.6, ARCH.5.2 |
| 4 | Environments, networks and control planes are separate. | ARCH.2.1, ARCH.2.2.7, ARCH.7.3 |
| 5 | One identity per person, phishing-resistant login, rights with a reason and an end. | BER.2.1, BER.5.8, BER.4.3, BER.4.1.2 |
| 6 | Least data: synthetic, then anonymised, then pseudonymised. Raw data stays in production. | ASST.3.2, ASST.3.7, ASST.3.8 |
| 7 | Data has an owner, a class and an expiry date. | ASST.2.1.1, ASST.2.5, ASST.7.2 |
| 8 | Every control produces evidence without extra work. | PERF.5.1, DET.3.6 |
