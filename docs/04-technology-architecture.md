# 4 Technology Architecture

## Cluster topology: Hub and hosted clusters

All workload clusters use **Hosted Control Planes (HCP)**. Their control planes (etcd, kube-apiserver, controllers, OAuth) run as pods on a dedicated **Hub cluster** in the Admin network. Their worker nodes run in the User network. Control plane and workloads therefore never share a node or a network segment (APP.4.4.A14, A.15, NET.1.1.A21).

```mermaid
flowchart TB
  subgraph ADMIN[Admin network]
    subgraph HUB[Hub cluster - standalone OpenShift]
      MCE[multicluster engine<br/>HyperShift operator]
      ACM[ACM hub]
      ACSC[ACS Central]
      ARGO[Platform GitOps]
      LOKI[LokiStack]
      subgraph HCP[Hosted control planes - one namespace each]
        CP1[services CP]
        CP2[build CP]
        CP3[dev CP]
        CP4[test CP]
      end
    end
  end
  subgraph USER[User network]
    W1[Services workers]
    W2[Build workers]
    W3[Development workers]
    W4[Test workers]
  end
  W1 -. API / Konnectivity .-> CP1
  W2 -. API / Konnectivity .-> CP2
  W3 -. API / Konnectivity .-> CP3
  W4 -. API / Konnectivity .-> CP4
  MCE --> HCP
```

| Cluster | Type | Runs | Protection need | Why separate |
|---------|------|------|-----------------|--------------|
| **Hub** | Standalone, 3+ nodes, Admin network | MCE/HyperShift, all hosted control planes, ACM, ACS Central, platform GitOps, LokiStack | very high | Controls every other cluster; admins only |
| **Services** | Hosted | GitLab, Quay, TAS, TPA, Keycloak, dependency proxy, secret store | high | Holds source code, artifacts, signing services |
| **Build** | Hosted | Pipelines only, no interactive users | high | Build integrity; a compromised workspace must not reach builds |
| **Development** | Hosted | Developer Hub, Dev Spaces | normal | Many users, untrusted code in workspaces |
| **Test** | Hosted | Integration, security and acceptance tests | normal | Test traffic stays away from build and source |

Separate clusters cover USER.PM.C9 and OPS.1.1.6.A13. The network design is in [Network Architecture](05-network-architecture.md).

### Why Hosted Control Planes

- **Network separation:** Control-plane endpoints sit only in the Admin network. Workers connect *outbound* to them. The control plane reaches nodes only through the Konnectivity tunnel that the workers open. There is no inbound path from the User network to the Hub nodes.
- **Admin separation:** Users of a hosted cluster cannot see or touch its etcd, API server pods or control-plane nodes.
- **Uniform lifecycle:** Control-plane upgrades are a change to one `HostedCluster` resource in Git (OPS.1.1.3). Node pools upgrade separately.
- **Fewer machines:** Five clusters need control-plane hardware only for the Hub.

### Hub cluster layout

```mermaid
flowchart TB
  subgraph HUB[Hub cluster]
    subgraph cpn[Control-plane nodes x3]
      HETCD[Hub etcd + API]
    end
    subgraph hcpn[HCP nodes x3+ - tainted, labelled for control planes]
      NS1[clusters-services]
      NS2[clusters-build]
      NS3[clusters-dev]
      NS4[clusters-test]
    end
    subgraph mgmt[Management nodes]
      ACM[ACM]
      ACSC[ACS Central]
      ARGO[GitOps]
      LOKI[LokiStack]
      KCA[Admin Keycloak]
    end
    MLB[MetalLB<br/>API, OAuth, Ignition,<br/>Konnectivity VIPs]
    ODF[(Encrypted storage<br/>for hosted etcd)]
  end
  hcpn --> ODF
  MLB --> hcpn
```

- Hosted control planes use the `HighlyAvailable` policy: 3 etcd and API replicas spread across HCP nodes (APP.4.4.A19).
- Each hosted control plane has its own namespace with a default-deny NetworkPolicy.
- The Hub uses its **own admin identity provider** (admin Keycloak tied to the admin directory tier, hardware MFA). This avoids a circular dependency on the Services cluster and keeps admin and user identities apart (OPS.1.1.2.A22).

### Services cluster layout

```mermaid
flowchart TB
  subgraph S[Services cluster - workers only]
    subgraph infra[Infra nodes]
      ING[Ingress VIP]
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
      NX[Dependency proxy]
    end
    ODF[(ODF storage<br/>encrypted)]
  end
  app --> ODF
  sec --> ODF
```

Dedicated, tainted nodes isolate security services (APP.4.4.A14). Only the security nodes may reach the HSM.

## Platform hardening baseline

| Area | Setting | Requirement |
|------|---------|-------------|
| Install | Disconnected install from mirrored, signature-verified release images | USER.INST.2, APP.6.A5 |
| Control planes | Hosted on Hub, endpoints in Admin network only | APP.4.4.A14, A.15 |
| Nodes | RHCOS (immutable), SELinux enforcing, secure boot, TPM-bound LUKS disk encryption | SYS.1.3, APP.4.4.A17 |
| etcd | Encryption at rest (AES-GCM) on Hub and every hosted cluster | APP.4.4.A20 |
| Workloads | `restricted-v2` SCC, no root, read-only root FS, resource limits | SYS.1.6.A15, A.17, A.23 |
| Images | Only from internal Quay; `ImageDigestMirrorSet`; signature policy | SYS.1.6.A6, A.12 |
| Service accounts | No token automount by default; one SA per workload | APP.4.4.A9 |
| Time | Chrony to internal NTP on all nodes | OPS.1.1.5.A4 |
| Audit | API audit profile `WriteRequestBodies` on Hub, Services and Build | OPS.1.1.5.A3, A.11 |
| Compliance | Compliance Operator BSI profiles, daily scan, remediation reviewed via GitOps | APP.4.4.A13 |
| Integrity | File Integrity Operator on all nodes | CON.8.A19, DER.1.A18 |
| Availability | HA hosted control planes, PodDisruptionBudgets, ODF 3-way replication | APP.4.4.A19 |
| Backup | Hub etcd daily; OADP on Hub backs up each hosted control plane; OADP in each hosted cluster for namespaces + PVs; offsite copy; restore tested quarterly | CON.3.A5, A.15, APP.4.4.A5 |
| Updates | EUS channel, monthly patch window; hosted clusters Test first, then the others; Hub versions follow the MCE support matrix | OPS.1.1.3.A15 |
