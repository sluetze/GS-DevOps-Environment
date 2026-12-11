# 4 Technology Architecture

## Cluster topology

Four OpenShift clusters separate duties and protection needs (USER.PM.C9, APP.4.4.A15, OPS.1.1.6.A13).

| Cluster | Purpose | Protection need | Why separate |
|---------|---------|-----------------|--------------|
| **Management** | ACM, GitOps, ACS Central, Quay, TAS, TPA, Keycloak, GitLab, logging store | high | Holds the crown jewels: source, keys, policies |
| **Build** | Pipelines only, no interactive users | high | Build integrity; a compromised workspace must not reach builds |
| **Development** | Developer Hub, Dev Spaces | normal | Many users, untrusted code in workspaces |
| **Test** | Integration, security and acceptance tests | normal | No test traffic near build or source |

Each cluster: 3 control-plane nodes, ≥ 3 workers, RHCOS. Hosted on bare metal or a dedicated virtualisation layer (then model SYS.1.5 too).

## Network zones

```mermaid
flowchart LR
  subgraph DMZ[Mirror zone / DMZ]
    MR[oc-mirror host<br/>+ content scanner]
  end
  subgraph MGMTNET[Management network]
    BMC[BMC / IPMI]
    BAST[Admin bastion<br/>MFA, session recording]
  end
  subgraph CORE[Platform zone]
    M[Management cluster]
    B[Build cluster]
    D[Development cluster]
    T[Test cluster]
  end
  subgraph CLIENT[Client zone]
    WS([Developer workstations])
  end
  subgraph SEC[Security services]
    HSM[(HSM)]
    SIEM[(SIEM)]
    BK[(Backup)]
  end

  MR -- one-way import --> M
  WS -- HTTPS 443 via ingress --> D
  WS -- HTTPS 443 --> M
  BAST -- API 6443 --> CORE
  BAST --> BMC
  B -- push --> M
  D -- git, registry --> M
  T -- pull --> M
  M --> HSM
  CORE --> SIEM
  CORE --> BK
```

Rules (NET.1.1.A4, A.21, SYS.1.6.A5):

- Workstations reach only the ingress of Development and the UI endpoints of Management. No access to the Build or Test API.
- Cluster APIs are reachable only from the admin bastion.
- Build cluster has **no ingress for users** and egress only to Management (registry, dependency proxy, TAS).
- HSM is reachable only from TAS pods on dedicated nodes.
- Default-deny `NetworkPolicy` and `AdminNetworkPolicy` in every namespace; `EgressFirewall` per tenant (APP.4.4.A7, A.18).

## Deployment view: Management cluster

```mermaid
flowchart TB
  subgraph M[Management cluster]
    subgraph infra[Infra nodes - dedicated]
      ING[Ingress]
      LOKI[LokiStack]
      MON[Monitoring]
    end
    subgraph sec[Security nodes - tainted]
      TAS[TAS: Fulcio, Rekor, Trillian]
      KC[Keycloak]
      VAULT[Secret store]
    end
    subgraph app[Worker nodes]
      Q[Quay + Clair]
      GL[GitLab]
      TPA[TPA]
      ACS[ACS Central]
      ACM[ACM hub]
      ARGO[GitOps]
      NX[Dependency proxy]
    end
    ODF[(ODF storage<br/>encrypted)]
  end
  app --> ODF
  sec --> ODF
  infra --> ODF
```

Dedicated, tainted nodes isolate security services (APP.4.4.A14).

## Platform hardening baseline

| Area | Setting | Requirement |
|------|---------|-------------|
| Install | Disconnected install from mirrored, signature-verified release images | USER.INST.2, APP.6.A5 |
| Nodes | RHCOS (immutable), FIPS mode, SELinux enforcing, TPM-backed disk encryption | SYS.1.3, APP.4.4.A17 |
| etcd | Encryption at rest (AES-GCM) | APP.4.4.A20 |
| Workloads | `restricted-v2` SCC, no root, read-only root FS, resource limits | SYS.1.6.A15, A.17, A.23 |
| Images | Only from internal Quay; `ImageDigestMirrorSet`; signature policy | SYS.1.6.A6, A.12 |
| Service accounts | No token automount by default; one SA per workload | APP.4.4.A9 |
| Time | Chrony to internal NTP on all nodes | OPS.1.1.5.A4 |
| Audit | API audit profile `WriteRequestBodies` on Management and Build | OPS.1.1.5.A3, A.11 |
| Compliance | Compliance Operator BSI profiles, daily scan, auto-remediation reviewed via GitOps | APP.4.4.A13 |
| Integrity | File Integrity Operator on all nodes | CON.8.A19, DER.1.A18 |
| Availability | 3 control-plane nodes, PodDisruptionBudgets, ODF 3-way replication | APP.4.4.A19 |
| Backup | etcd daily, OADP for namespaces + PVs, offsite copy, restore tested quarterly | CON.3.A5, A.15, APP.4.4.A5 |
| Updates | EUS channel, monthly patch window; test cluster first | OPS.1.1.3.A15 |
