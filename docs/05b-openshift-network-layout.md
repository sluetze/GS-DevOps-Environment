# 5b OpenShift Network Layout

This doc shows the networks *inside* OpenShift: on the Hub, inside each hosted cluster, and between them. [Network Architecture](05-network-architecture.md) covers the zones and firewall around them.

## Overview

```mermaid
flowchart TB
  subgraph ADMIN[Admin network]
    subgraph MGMTV[Admin VLAN]
      HUBN[Hub nodes<br/>machine network]
      HING[Hub ingress 'default'<br/>console, ACM, ACS, Argo CD]
    end
    subgraph EPV[HCP endpoint VLAN]
      R1[VIP services CP]
      R2[VIP build CP]
      R3[VIP dev CP]
      R4[VIP test CP]
      HAG[VIP agents<br/>Hub API + ACS sensor endpoint]
    end
  end
  subgraph USER[User network]
    subgraph S[VLAN services]
      SU[ingress 'default'<br/>UIs for people]
      SI[ingress 'internal'<br/>git, registry, deps, TAS]
    end
    subgraph B[VLAN build]
      BW[ingress 'default'<br/>webhooks only]
    end
    subgraph D[VLAN dev]
      DU[ingress 'default'<br/>RHDH, Dev Spaces, console]
    end
    subgraph T[VLAN test]
      TU[ingress 'default'<br/>apps under test, console]
    end
  end
  DEVNET([Developer network]) --> SU & DU & TU
  B & D & T --> SI
  SI -. webhook .-> BW
  S --> R1
  B --> R2
  D --> R3
  T --> R4
  USER --> HAG
  PAW([Admin workstations]) --> HING
```

## Hub cluster

| Network | Where | Carries |
|---------|-------|---------|
| Machine network | Admin VLAN, primary NIC | Node traffic, Hub API, Hub ingress `default` |
| HCP endpoint VLAN | Secondary NIC on HCP nodes (NMState), MetalLB L2 advertisement bound to this NIC only | One VIP per hosted control plane, plus the agents VIP |
| Cluster network | OVN-Kubernetes, e.g. `10.128.0.0/14` | Pods, including all hosted control planes |
| Service network | e.g. `172.30.0.0/16` | ClusterIP services |

**Ingress on the Hub**

- `default` IngressController: admin UIs only (console, ACM, ACS, Argo CD, Grafana). It is announced only on the Admin VLAN.
- `agents` IngressController (sharded by label): the ACS Central route for sensors. It is announced on the endpoint VLAN, together with the Hub API VIP for the ACM agents.
- **Hosted control-plane endpoints** do not use the Hub's `default` ingress. Each hosted cluster publishes API, OAuth, Konnectivity and Ignition as **Routes with explicit hostnames**. HyperShift then serves them through a router in that cluster's HCP namespace, behind **one MetalLB VIP per hosted cluster**. A firewall rule is then one VIP and port 443 per cluster. *Check this publishing mode against the HCP docs for the chosen OpenShift version.*

```mermaid
flowchart LR
  subgraph HUB[Hub cluster]
    subgraph NS[namespace clusters-dev]
      RT[HCP router]
      KAS[kube-apiserver x3]
      KON[konnectivity-server]
      IGN[ignition-server]
      OA[oauth-server<br/>not used with external OIDC]
      ETCD[(etcd x3)]
    end
    LB[MetalLB VIP<br/>endpoint VLAN]
  end
  LB --> RT
  RT --> KAS & KON & IGN
  KAS --> ETCD
  NP[[NetworkPolicy: only router and<br/>Hub operators may enter]] -.- NS
```

## Hosted clusters

Each hosted cluster has its own OVN-Kubernetes instance. Pod and service networks never route between clusters. All cross-cluster traffic leaves through node IPs or egress IPs and crosses the firewall.

| Cluster | Machine network | Cluster network | Service network |
|---------|-----------------|-----------------|-----------------|
| Hub | Admin VLAN | 10.128.0.0/14 | 172.30.0.0/16 |
| Services | VLAN services | 10.132.0.0/14 | 172.24.0.0/16 |
| Build | VLAN build | 10.136.0.0/14 | 172.25.0.0/16 |
| Development | VLAN dev | 10.140.0.0/14 | 172.26.0.0/16 |
| Test | VLAN test | 10.144.0.0/14 | 172.27.0.0/16 |

CIDRs are examples. Keep clear of `172.20.0.0/16`, which the node-local API proxy uses. Non-overlapping ranges are not technically required, but they keep logs and SIEM correlation unambiguous.

**How hosted workers reach their control plane**

```mermaid
flowchart LR
  subgraph W[Hosted worker node - User network]
    POD[Pod] -- kubernetes svc --> PX[kube-apiserver-proxy<br/>HAProxy static pod<br/>on every node]
    KL[kubelet] --> PX
    KA[konnectivity-agent]
  end
  PX -- 443 --> VIP[HCP VIP<br/>endpoint VLAN]
  KA -- 443, opens tunnel --> VIP
  VIP -. logs, exec, webhooks<br/>back through tunnel .-> KA
```

- Pods use the normal `kubernetes` service. A local HAProxy on each node forwards it to the cluster's HCP VIP, so pods never need routes into the Admin network.
- Every connection starts on the worker. The control plane uses only the Konnectivity tunnel.

**Node pools and ingress placement**

| Cluster | NodePools | IngressControllers (MetalLB VIP in own VLAN) | Reachable from |
|---------|-----------|----------------------------------------------|----------------|
| Services | `infra`, `security` (tainted), `worker` | `default`: GitLab, Quay, Keycloak, TPA UIs | Developer network |
| | | `internal` (route label `ingress=internal`): git, registry, dependency proxy, TAS | Build, Dev, Test VLANs |
| Build | `infra`, `worker` | `default`: Tekton EventListener only | Services VLAN |
| Development | `infra`, `worker` | `default`: RHDH, Dev Spaces, console | Developer network |
| Test | `infra`, `worker` | `default`: apps under test, console | Developer network |

- IngressControllers run on the `infra` node pool (`nodePlacement`). Their endpoint strategy is `LoadBalancerService` with MetalLB in the hosted cluster.
- Two shards on Services keep human traffic and machine traffic on different VIPs, so the firewall can treat them differently (NET.1.1.A23).
- Hosted clusters use **direct authentication with external OIDC** (Keycloak) instead of the OAuth server on the Hub. People's browsers and `oc` never need to reach the endpoint VLAN.

## Inside each cluster

```mermaid
flowchart LR
  subgraph NSA[namespace team-a]
    A1[app] --> A2[db]
  end
  subgraph NSB[namespace team-b]
    B1[app]
  end
  ING[IngressController] --> A1
  A1 -- egress IP 10.x.y.10 --> EXT[Services 'internal' VIP]
  B1 -. blocked by default deny .-> A2
```

| Layer | Object | Rule |
|-------|--------|------|
| Cluster | `AdminNetworkPolicy` | Deny traffic between tenant namespaces; always allow DNS and the monitoring stack |
| Cluster | `BaselineAdminNetworkPolicy` | Default deny for anything not allowed |
| Namespace | `NetworkPolicy` | Allow only from the ingress controller and named peers |
| Namespace | `EgressFirewall` | Allow only the destinations the app needs, e.g. the Services `internal` VIP |
| Namespace | `EgressIP` | Fixed source IP per tenant, so the perimeter firewall and SIEM can tell tenants apart |
| Optional | User-defined networks (UDN) | Hard L2/L3 isolation for workspaces in Dev Spaces |

Requirements covered: APP.4.4.A7, A.14, A.15, A.18; SYS.1.6.A5; NET.1.1.A21, A.23, A.33.
