# 5 Network Architecture

## Networks

| Network | Purpose | Who / what lives here |
|---------|---------|-----------------------|
| **Admin network** | Control and administration | Admin VLAN: Hub nodes, admin bastion, privileged access workstations, BMC/IPMI. HCP endpoint VLAN: one VIP per hosted control plane, plus the agents VIP |
| **User network** | Workloads ("user plane") | Worker nodes and ingress VIPs of the hosted clusters, one VLAN per cluster |
| **Developer network** | People who build software | Developer, tester and product-owner workstations or VDI |
| Infrastructure services | Shared security services | HSM, SIEM, backup target, NTP, corporate PKI, directory |
| Mirror zone (DMZ) | Only door for external content | `oc-mirror` host, content scanner |

```mermaid
flowchart LR
  subgraph DEVNET[Developer network]
    WS([Developer / tester<br/>workstations])
  end

  subgraph USER[User network]
    V1[VLAN services<br/>Services workers]
    V2[VLAN build<br/>Build workers]
    V3[VLAN dev<br/>Development workers]
    V4[VLAN test<br/>Test workers]
  end

  subgraph ADMIN[Admin network]
    PAW([Admin workstations])
    BAST[Admin bastion<br/>MFA, session recording]
    BMC[BMC / IPMI]
    HUB[Hub cluster<br/>+ hosted control planes]
    VIP[HCP endpoint VLAN<br/>one VIP per hosted cluster]
  end

  subgraph INFRA[Infrastructure services]
    HSM[(HSM)]
    SIEM[(SIEM / Backup / NTP)]
  end

  subgraph DMZ[Mirror zone - DMZ]
    MIR[oc-mirror + scanner]
  end

  WS -- 443 ingress --> V1 & V3 & V4
  V2 & V3 & V4 -- git, registry 443 --> V1
  V1 -- webhook 443 --> V2
  V1 & V2 & V3 & V4 -- own HCP only --> VIP
  VIP --- HUB
  PAW --> BAST --> HUB
  BAST --> BMC
  V1 -- PKCS#11 --> HSM
  USER -- logs, time, backup --> SIEM
  MIR -- push 443 --> V1
```

Every arrow crosses the segmentation firewall, and there are no other paths (NET.1.1.A4, A.23). Nothing goes from the Developer network into the Admin network. The Admin network has its own physical switches, or at least its own VRF (NET.1.1.A21; A.32 for high protection needs).

## Allowed flows

Everything not listed is denied. ✅ = allowed, — = denied.

| From ↓ / To → | Admin | User: services | User: build | User: dev | User: test | Infra |
|---------------|:-----:|:--------------:|:-----------:|:---------:|:----------:|:-----:|
| **Admin** (bastion) | ✅ | ✅ ssh (break-glass) | ✅ ssh (break-glass) | ✅ ssh (break-glass) | ✅ ssh (break-glass) | ✅ |
| **User: services** | ✅ ① | — | ✅ ⑦ | — | — | ✅ ④ |
| **User: build** | ✅ ① | ✅ ② | — | — | — | ✅ ⑤ |
| **User: dev** | ✅ ① | ✅ ② | — | — | — | ✅ ⑤ |
| **User: test** | ✅ ① | ✅ ② | — | — | — | ✅ ⑤ |
| **Developer** | — | ✅ ③ | — | ✅ ③ | ✅ ③ | ✅ AD |
| **Mirror zone** | — | ✅ ⑥ | — | — | — | — |

1. Into the HCP endpoint VLAN only, never the Admin VLAN. Workers reach **their own** hosted control-plane VIP (443), and ACM agents and ACS sensors reach the agents VIP. These connections always start in the User network. Details are in [OpenShift Network Layout](05b-openshift-network-layout.md).
2. HTTPS 443 to the Services ingress: Git, registry, dependency proxy, TAS, TPA.
3. HTTPS 443 to ingress VIPs only. No cluster API access from the Developer network: developers use `oc` inside Dev Spaces.
4. Security nodes to HSM (PKCS#11); all nodes to SIEM, NTP, backup.
5. Logs to SIEM, time from NTP, backups.
6. The mirror host pushes curated content into Quay and the dependency proxy (443). Nothing inside connects out to the mirror zone.
7. GitLab webhook to the Pipelines trigger in the Build cluster (443).

**Key properties**

- The **Developer network never reaches the Admin network.** Admin work runs only from admin workstations through the bastion (OPS.1.1.2.A16, SYS.1.6.A5).
- The **Build VLAN accepts no connections from people.** Its only inbound flow is the GitLab webhook from the Services VLAN.
- The **control plane initiates nothing** into the User network. Logs, `exec` and webhooks run through the Konnectivity tunnel that the workers open.
- No zone has a direct route to the internet (NET.1.1.A12).

## Hosted control-plane connection

```mermaid
sequenceDiagram
  participant W as Worker node (User network)
  participant FW as Firewall
  participant V as HCP VIPs (Admin network)
  participant CP as Hosted control plane (Hub)
  W->>FW: Ignition 443 (first boot)
  FW->>V: allowed: own cluster only
  V->>CP: Ignition config
  W->>V: kubelet to API 6443 (mTLS)
  W->>V: Konnectivity agent opens tunnel 443
  CP-->>W: logs / exec / webhooks through tunnel
  Note over W,CP: All connections start in the User network
```

## Inside the clusters

| Layer | Control | Requirement |
|-------|---------|-------------|
| Namespace | Default-deny `NetworkPolicy`; allow-lists per app | APP.4.4.A7, A.18 |
| Cluster | `AdminNetworkPolicy` for platform-wide rules (e.g. block cloud metadata, allow DNS) | APP.4.4.A7 |
| Egress | `EgressFirewall` per tenant; egress IPs per tenant so the firewall can tell tenants apart | NET.1.1.A23 |
| Ingress | Separate ingress controllers for user-facing and internal routes; TLS from corporate PKI | NET.1.1.A7 |
| Visibility | ACS network graph and baseline; alerts on unexpected flows | DER.1.A9 |

## NET.1.1 coverage

| Req | How |
|-----|-----|
| A1–A3, A16, A17, A22, A25 | This document plus firewall rule set in Git |
| A4, A23 | Zones and segmentation firewall |
| A5, A6 | Developer network separate from User network |
| A7 | TLS everywhere, mTLS for control plane |
| A8, A12, A18 | No internet route; mirror zone in DMZ (P-A-P via mirror host) |
| A13–A15 | Network plan versioned in Git; firewall rules checked against it quarterly |
| A19 | Infrastructure services in their own zone |
| A21, A32 | Separate Admin network, physically separate for high protection needs |
| A24 | VLAN per hosted cluster in the User network |
| A33 | NetworkPolicy micro-segmentation |
