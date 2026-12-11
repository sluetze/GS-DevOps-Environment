# 1 System Context

The **DevOps Environment** is treated as one system. Everything outside it is an actor or an external system.

```mermaid
flowchart TB
  subgraph people[Actors]
    DEV([Developer])
    TST([Tester])
    PO([Product owner / Release approver])
    OPS([Platform admin])
    ISB([ISB / Auditor])
  end

  SYS[["<b>DevOps Environment</b><br/>(on-prem OpenShift)"]]

  subgraph ext[External systems]
    IDP[(Corporate directory<br/>AD / LDAP)]
    SIEM[(SIEM / SOC)]
    BKP[(Backup target)]
    HSM[(HSM)]
    PKI[(Corporate PKI)]
    NTP[(NTP)]
    TICK[(Ticket / change system)]
    MIR[Mirror zone in DMZ<br/>import pipeline: signature check,<br/>malware scan, quarantine]
    CUST([Customers / production])
  end

  DEV -- code, workspaces --> SYS
  TST -- tests, results --> SYS
  PO -- approves release --> SYS
  OPS -- operates via GitOps --> SYS
  ISB -- reads reports, evidence --> SYS

  SYS -- authenticate --> IDP
  SYS -- audit and security logs --> SIEM
  SYS -- backups --> BKP
  SYS -- release signing key --> HSM
  SYS -- certificates --> PKI
  SYS -- time --> NTP
  SYS -- change records --> TICK
  MIR -- curated, scanned content<br/>(one-way import) --> SYS
  SYS -- signed artifacts, SBOM, VEX,<br/>security advisories --> CUST
```

## Interfaces

| Interface | Direction | Protocol | Protection |
|-----------|-----------|----------|------------|
| Corporate directory | out | LDAPS / OIDC via Keycloak | TLS, service account, read-only |
| SIEM | out | Syslog-TLS / HTTPS | TLS, mutual auth |
| Backup | out | S3 (OADP) | TLS, encrypted backups |
| HSM | out | PKCS#11 | Own zone; only the release signer and Fulcio; quorum for key administration |
| Mirror zone | in only | HTTPS pull from mirror registry | Content checked for signatures and scanned before import |
| Release delivery | out | OCI registry / HTTPS | Signed artifacts, SBOM, provenance |

No interactive internet access exists from inside the system. All external content comes in through the mirror zone (principle P7).
