# 3 Platform

TOGAF phases C (applications) and D (technology). Grundschutz++ practices ARCH.7 to ARCH.9, KONF.

## Building blocks

```mermaid
flowchart LR
  subgraph use[Workspaces]
    direction LR
    RHDH[Developer Hub]
    DSP[Dev Spaces]
    RHOAI[OpenShift AI<br/>workbenches, pipelines,<br/>training, model registry]
  end
  subgraph chain[Shared supply chain]
    direction LR
    GIT[GitLab]
    PIPE[OpenShift Pipelines<br/>Tekton Chains]
    GATE[Conforma]
    TAS[Trusted Artifact Signer]
    TPA[Trusted Profile Analyzer]
    QUAY[Quay]
    PROXY[Dependency proxy]
  end
  subgraph base[Shared security base]
    direction LR
    KC[Keycloak]
    VAULT[Secret store + HSM]
    ACS[Advanced Cluster Security]
    LOG[OpenShift Logging]
    ACM[Advanced Cluster Management<br/>GitOps, Compliance Operator]
    ODF[Data Foundation]
  end
  use --> chain --> base
```

Models use the same chain as software, so there is one release process and one set of evidence.

Open slots that need a tool selection record (BES.4.3): GitLab, secret store, dependency proxy, scan engines, pseudonymisation tool, VDI.

## Deployment

```mermaid
flowchart TB
  subgraph siteA[Site A]
    subgraph HUB[Hub cluster - Admin network - own hardware]
      MG[ACM, ACS Central,<br/>GitOps, logging, admin Keycloak]
      PA[Pool A<br/>control planes of<br/>Services, Build]
      PB[Pool B<br/>control planes of<br/>Development, Test]
      PC[Pool C<br/>control plane of<br/>Data Science]
    end
    subgraph W[Worker nodes - User network]
      S[Services]
      B[Build]
      D[Development]
      T[Test]
      AI[Data Science<br/>+ GPU nodes]
    end
    STG[Staging Hub<br/>with one hosted cluster]
  end
  subgraph siteB[Site B]
    HUB2[Standby Hub]
    SP[Spare workers for<br/>Services and Build]
    BK[(Backups, release archive)]
  end
  S & B -. outbound only .-> PA
  D & T -. outbound only .-> PB
  AI -. outbound only .-> PC
  HUB -- backup --> BK -. restore .-> HUB2
```

| Decision | Why |
|---|---|
| Hosted control planes on a separate Hub | Admin and user networks stay apart (ARCH.2.2.7, K4) |
| Hub on its own hardware, with its own login | No circular dependency on Services (ARCH.7.2) |
| Development, Test and Data Science on their own workers | ARCH.7.3, TEST.3.1.5 |
| Control planes in three pools by trust level | Untrusted code never shares a node with Services or Build control planes |
| Staging Hub | Platform changes are tested first (TEST.4.1.2) |
| Services and Build recoverable at site B | P5 needs high availability (ARCH.8.3, NOT.4.11) |

## Isolation of untrusted code

Workspaces, workbenches, training jobs and build tasks run code nobody has reviewed yet. KONF.6.1.2 is therefore selected for them.

```mermaid
flowchart LR
  subgraph node[Worker node - only one trust level]
    subgraph ns[Project namespace]
      subgraph uns[User namespace]
        POD[Workspace or workbench<br/>no root, seccomp,<br/>SELinux category]
      end
    end
  end
  POD -- NetworkPolicy --> PROXY[Dependency proxy, Git]
  POD -. blocked .-> OTHER[Other projects,<br/>API of other clusters,<br/>internet]
```

| Layer | Control |
|---|---|
| Linux user namespace, `restricted-v3` SCC | KONF.6.1, KONF.6.1.2, K2 |
| SELinux category and seccomp per pod | KONF.6.1.1, KONF.7.13, KONF.7.16 |
| Node pool per project for data class D2; per trust level for the rest | ARCH.7.1 |
| NetworkPolicy, default deny | ARCH.2.3 |
| ACS runtime policies | KONF.7.3, REA.2.2 |

**No Kata containers for now.** Red Hat lists sandboxed containers on hosted control planes as [Technology Preview](https://docs.redhat.com/en/documentation/openshift_sandboxed_containers/1.13/plan-hcp_compatibility), without support for disconnected bare metal and without GPUs. This platform is all three. The remaining risk is [R3](08-risk-and-decisions.md#risks), and [ADR-3](08-risk-and-decisions.md#decisions) names the alternative.

## Baseline

| Area | Setting | Controls |
|---|---|---|
| Nodes | RHCOS, secure boot, TPM-bound disk encryption, USB storage off | KONF.2.4, KONF.2.9, KONF.3.1, KONF.3.2, KONF.3.7 |
| Kernel | SELinux enforcing, signed modules, including the GPU driver | KONF.7.14, KONF.7.16 |
| Configuration | Git is the reference state. GitOps corrects drift, and the Compliance Operator scans daily. | KONF.2.1, KONF.2.5, KONF.10.5 |
| Images | Signed, by digest, from Quay only | KONF.7.9, KONF.7.10, K1 |
| Functions | Unused operator components, cluster capabilities and telemetry are off | KONF.2.4.2, KONF.10.4 |
| Extensions | Allow-lists for Developer Hub plug-ins, IDE and JupyterLab extensions | KONF.11.7 |
| Encryption | TLS and algorithms as in BSI TR-02102. No plain HTTP. | KONF.10.2, KONF.14.1, KONF.14.1.1 |
| Storage | Encrypted, one key per bucket | KONF.11.8 |
| Limits | Quota per project, Kueue for GPUs, no overcommit on Hub and Services | KONF.9.2, KONF.15.1, KONF.15.2, KONF.15.4 |
| Accounts | Default accounts removed | KONF.2.3, KONF.10.3, BER.5.6 |

**Evidence gap:** Red Hat's BSI profiles for the Compliance Operator target the 2023 modules SYS.1.6 and APP.4.4. We found no Grundschutz++ profile. Until one exists, scan results must be assigned to Grundschutz++ controls by hand, using K1 to K9 as the bridge.
