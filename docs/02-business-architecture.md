# 2 Business Architecture

## Roles and separation of duties

TR-03185 (USER.PM.D.4, PROD.PM.C.2, PROD.TEST.A.5) and ORP.1.A4 require that conflicting tasks are held by different people. The platform enforces this with RBAC groups from the corporate directory.

```mermaid
flowchart LR
  subgraph Build[Create]
    DEV[Developer]
  end
  subgraph Verify[Verify]
    REV[Reviewer]
    TST[Tester]
    SEC[Security champion]
  end
  subgraph Decide[Approve]
    PO[Product owner]
    ISB[ISB]
  end
  subgraph Run[Operate]
    PA[Platform admin]
    KC[Key custodian]
  end
  DEV -- merge request --> REV
  REV -- merged --> TST
  TST -- test report --> PO
  SEC -- threat model, findings --> PO
  PO -- release approval --> RS[[Release signer<br/>automated]]
  KC -- key administration<br/>quorum --> HSM[(HSM)]
  RS -- sign --> HSM
  ISB -. involved in security changes .-> PA
```

| Role | May | May not |
|------|-----|---------|
| Developer | Push to feature branches, start pipelines | Merge own MR, approve release, touch signing keys |
| Reviewer | Approve MR (four-eyes) | Approve own code |
| Tester | Run tests, record results | Change code under test |
| Product owner | Approve release | Change pipeline definitions |
| Platform admin | Change platform via GitOps MR | Approve own platform MR, access release key |
| Key custodian | Key generation, backup, restore (quorum) | Develop or release software, sign artifacts |
| ISB | Read everything, approve security exceptions | Administer the platform |

## Value stream: secure software lifecycle

This follows the phases of TR-03185 chapter 1.3.2.

```mermaid
flowchart LR
  A[Plan<br/>security reqs,<br/>protection needs] --> B[Design<br/>threat model,<br/>design review]
  B --> C[Implement<br/>coding rules,<br/>peer review]
  C --> D[Build<br/>hermetic, signed,<br/>SBOM]
  D --> E[Test<br/>functional, security,<br/>pentest]
  E --> F[Release<br/>approval, version,<br/>advisory]
  F --> G[Maintain<br/>vuln mgmt,<br/>patches]
  G --> H[Decommission]
  G -. new finding .-> B
```

| Phase | TR-03185 | Platform support | Evidence |
|-------|----------|------------------|----------|
| Plan | PROD.PM.A.1–3, A.13 | Software templates in Developer Hub create repo, threat-model file, security requirements file | Repo with `SECURITY-REQUIREMENTS.md` |
| Design | PROD.DEV.B, C, D, E | Threat model as code, review by MR approval of non-author | Approved MR |
| Implement | PROD.DEV.A.4, F, H | Branch protection, linters, SAST in pipeline, Dev Spaces | MR history, scan reports |
| Build | PROD.DEV.G, I, L | Hermetic pipeline, Tekton Chains provenance, SBOM | Signed provenance, SBOM in TPA |
| Test | PROD.TEST.A, D | Separate test cluster, ACS scan, DAST, regression suite | Test reports attached to release |
| Release | PROD.REL, PROD.PM.A.14 | Release gate: policy check + PO approval + signing | Rekor entry, release record |
| Maintain | PROD.FIX.A | TPA matches SBOMs to new CVEs, ACS alerts, VEX | Advisories, VEX docs |
| Decommission | PROD.DECOM, USER.DECOM | Catalog lifecycle `deprecated`, access removal via GitOps | Decom checklist MR |

## Change process for the platform itself

All platform changes go through the same flow (OPS.1.1.3, USER.PATCH.A.*).

```mermaid
sequenceDiagram
  actor PA as Platform admin
  participant TK as Ticket system
  participant G as Git (platform repo)
  actor R as Second admin / ISB
  participant ARGO as OpenShift GitOps
  participant C as Clusters
  PA->>TK: Create change request (RfC)
  PA->>G: Open MR referencing RfC
  G->>G: CI: lint, policy check, dry-run
  R->>G: Review and approve (ISB if security-relevant)
  G->>ARGO: Merge to main
  ARGO->>C: Sync (test cluster first, then others)
  C-->>ARGO: Health status
  ARGO-->>TK: Close RfC with sync result
  Note over G,C: Rollback = revert MR (USER.PATCH.A.7)
```
