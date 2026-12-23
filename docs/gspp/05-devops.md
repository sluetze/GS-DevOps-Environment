# 5 DevOps

Business process P1, with P4 and P5. Grundschutz++ practices DEV and TEST.

## From commit to release

```mermaid
sequenceDiagram
  autonumber
  actor D as Developer
  actor R as Reviewer
  participant G as GitLab
  participant P as Build cluster
  participant X as Dependency proxy
  participant Q as Quay
  participant E as TAS and TPA
  participant T as Test cluster
  actor O as Product owner
  participant S as Release signer
  participant H as HSM

  D->>G: Merge request, signed commits
  G->>G: Secret scan, SAST, unit tests
  R->>G: Approve (never the author)
  G->>P: Webhook after merge
  P->>X: Fetch pinned dependencies
  P->>P: Hermetic build with hardening flags
  P->>Q: Image by digest
  P->>E: Signature, provenance, SBOM
  Q->>T: Deploy to test
  T->>G: Functional, DAST, load test reports
  O->>G: Approve release
  G->>S: Release request
  S->>S: Conforma checks signature, provenance,<br/>SBOM, test results, approval
  S->>H: Sign with release key
  S->>Q: Immutable release tag
  S->>E: Transparency log entry, VEX
```

If a check fails, the release stops and nothing is signed.

| Step | Controls |
|---|---|
| Protected branches, signed commits, reason in the merge request | DEV.2.4, DEV.4.10, TEST.2.2 |
| Independent approval | TEST.4.1, TEST.4.1.1 |
| Threat model and architecture document in every repository | DEV.2.1, DEV.2.2 |
| SAST, DAST, fuzzing of external interfaces | DEV.2.6, TEST.3.1.9 |
| Trusted sources, checksums, known vulnerabilities | DEV.4.2, DEV.4.4, DEV.4.5 |
| Hardening flags, hermetic and repeatable build | DEV.4.6, DEV.4.7 |
| SBOM before release | DEV.4.3, ASST.2.4 |
| Unprotected data never used in software tests; only D0 and D1 | TEST.3.1.4 |
| Signed release record in the transparency log | TEST.4.1.3, TEST.4.2, DET.3.8 |
| Verification guide and support period for users | DEV.5.1, DEV.5.2, DEV.5.3 |

The Build cluster cannot reach the HSM. The signer runs on dedicated nodes in Services and signs only what a product owner has approved.

## Import

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> Fetched: source on allow-list
  Requested --> Rejected: unknown source
  Fetched --> Quarantine
  Quarantine --> Approved: signature or checksum valid,<br/>two scan engines clean,<br/>licence and format allowed
  Quarantine --> Rejected: a check fails
  Approved --> Mirrored: pushed to Quay or dependency proxy
  Mirrored --> Blocked: new finding in the daily rescan
  Blocked --> Mirrored: exception with end date
  Mirrored --> [*]: no longer used
  Rejected --> [*]
```

The same path serves packages, images, IDE extensions, vulnerability data, patches and pre-trained models (DET.5.10.1, DET.5.10.2, KONF.7.8, ARCH.5.1.8).

## Updates and changes

```mermaid
flowchart LR
  N[New update or finding] --> I[Import]
  I --> ST[Staging Hub<br/>automatic]
  ST --> A{Approval}
  A -- yes --> W1[Test, Development,<br/>Data Science]
  W1 --> W2[Build, Services]
  W2 --> W3[Hub]
  A -- no --> N
  W1 & W2 & W3 -. revert in Git .-> RB[Previous version]
```

| Kind | Rule |
|---|---|
| Standard change | Merge request, automatic tests, one approver |
| Critical change | Also ISB approval, staging test and penetration test if exposed (TEST.3.1.11) |
| Emergency change | Two people, smallest test set, full review within 2 working days (TEST.4.4) |
| Fix for own products | Critical 7 days, high 30 days, medium next release (*proposal*) |

Updates stop for approval before they reach production clusters. That deviates from KONF.8.1.1 and is treated as risk [R7](08-risk-and-decisions.md#risks).

## Link to TR-03185

This assignment is ours. The requirement-level list stays in [`tr-03185-evidence.csv`](../../compliance/tr-03185-evidence.csv).

| TR-03185 | Grundschutz++ practice | Evidence |
|---|---|---|
| USER.PM | BES, PERS, BER | Tool records, role export |
| USER.TESTREL, USER.INST, USER.PATCH | TEST, KONF, DET.5 | Merge requests, staging reports |
| PROD.PM, PROD.DOC | DEV.1, DEV.2 | Repository template, documents |
| PROD.DEV | DEV.2, DEV.3, DEV.4 | Reviews, scans, SBOM, provenance |
| PROD.TEST | TEST.3 | Test reports |
| PROD.REL | TEST.4, DEV.5.3, DEV.6 | Signature, log entry |
| PROD.FIX | DET.5, DEV.5 | Advisories, VEX, fix times |
| USER.DECOM, PROD.DECOM | ASST.7 | Removal merge request |
