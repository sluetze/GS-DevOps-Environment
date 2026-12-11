# 5 Network Architecture

## Networks and zones

| Network | Zone | Contents | Separation |
|---------|------|----------|------------|
| **Admin network** | A1 Admin access | Privileged access workstations (PAW), admin bastion with session recording | Physically separate switches |
| | A2 Management | Hub nodes (machine network), Hub admin ingress, admin Keycloak | Physically separate switches |
| | A3 Out-of-band | BMC / IPMI of every server, switch management ports | Physically separate switches |
| | A4 Control-plane endpoints | One VIP per hosted control plane, plus the agents VIP | Own VLAN on dedicated Hub NICs, firewalled |
| | A5 Logging & monitoring | LokiStack ingestion VIP, SIEM collector | Own VLAN, firewalled |
| **User network** | U1–U4 | Workers and ingress VIPs of Services, Build, Development, Test (one VLAN each) | VLAN + firewall |
| **Developer network** | D1 | Developer, tester and product-owner workstations or VDI | Firewall |
| Infrastructure services | I1 Basic services | AD, NTP, DNS, PKI, backup target | Firewall |
| | I2 Key zone | HSM | Own VLAN, firewalled |
| Mirror zone (DMZ) | M1 | Import pipeline (`oc-mirror`, scanners, quarantine) | P-A-P to internet |

The Admin network is split into management segments as NET.1.1.A21 requires. Because the Admin network is rated *very high* for integrity, A1–A3 are physically separate (NET.1.1.A32). A4 and A5 are the only Admin zones that the User network can reach, and they contain no administrative endpoints.

```mermaid
flowchart LR
  subgraph DEVNET[Developer network]
    WS([Developer / tester<br/>workstations])
  end

  subgraph USER[User network]
    V1[U1 Services]
    V2[U2 Build]
    V3[U3 Development]
    V4[U4 Test]
  end

  subgraph ADMIN[Admin network]
    subgraph A1[A1 Admin access]
      PAW([PAW]) --> BAST[Bastion]
    end
    subgraph A2[A2 Management]
      HUB[Hub nodes]
    end
    subgraph A3[A3 Out-of-band]
      BMC[BMC / IPMI]
    end
    subgraph A4[A4 CP endpoints]
      VIP[HCP VIPs + agents VIP]
    end
    subgraph A5[A5 Logging]
      LOG[Log ingestion VIP]
    end
  end

  subgraph INFRA[Infrastructure services]
    HSM[(I2 HSM)]
    BASIC[(I1 AD, NTP, DNS,<br/>PKI, backup)]
  end

  subgraph DMZ[Mirror zone]
    MIR[Import pipeline]
  end

  WS -- 443 --> V1 & V3 & V4
  V2 & V3 & V4 -- git, registry --> V1
  V1 -- webhook --> V2
  USER -- own CP only --> VIP
  USER -- logs --> LOG
  VIP --- HUB
  LOG --- HUB
  BAST --> HUB & BMC
  V1 -- release signer only --> HSM
  USER --> BASIC
  MIR -- push --> V1
```

Every arrow crosses the segmentation firewall, and there are no other paths (NET.1.1.A4, A.23).

## Allowed flows

Everything not listed is denied.

| # | From | To | Port | Purpose |
|---|------|----|------|---------|
| F1 | A1 Admin access | A2, A3, U1–U4 | 22, 443, 6443 | Administration through the bastion only |
| F2 | U1–U4 | A4, **own** cluster VIP | 443 | API, Ignition, Konnectivity of its own control plane |
| F3 | U1–U4 | A4 agents VIP | 443, 6443 | ACM agent, ACS sensor |
| F4 | U1–U4, A2 | A5 log VIP | 443 | Log forwarding (Vector) |
| F5 | U2, U3, U4 | U1 `internal` ingress | 443 | Git, registry, dependency proxy, TAS |
| F6 | U1 `internal` ingress | U2 ingress | 443 | GitLab webhook to Pipelines trigger |
| F7 | D1 | U1, U3, U4 `default` ingress | 443 | UIs for people; Keycloak login |
| F8 | U1 security nodes (release signer, Fulcio) | I2 HSM | PKCS#11 | Signing |
| F9 | All | I1 | 53, 123, 636, 443 | DNS, NTP, LDAPS (Keycloak only), backup |
| F10 | M1 | U1 | 443 | Push of approved content into Quay and dependency proxy |
| F11 | A5 | SIEM | 6514 / 443 | Log export |

**Key properties**

- The **Developer network never reaches the Admin network.** Admin work runs only from PAWs through the bastion (OPS.1.1.2.A16, SYS.1.6.A5).
- **No User zone reaches A1, A2 or A3.** Only A4 and A5 are reachable, and only on the listed ports.
- The **Build VLAN accepts only the webhook (F6).** The Build cluster has no path to the HSM. Release signing runs on the Services cluster.
- The **control plane initiates nothing** into the User network. Logs, `exec` and webhooks run through the Konnectivity tunnel that the workers open.
- No zone has a direct route to the internet (NET.1.1.A12).
- **Production is outside the scope.** It pulls released artifacts from the U1 `default` ingress. There is no other connection (OPS.1.1.6.A13).

## Hosted control-plane connection

```mermaid
sequenceDiagram
  participant W as Worker node (User network)
  participant FW as Firewall
  participant V as HCP VIP (zone A4)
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
| A1–A3, A16, A17, A20, A22, A25, A26 | This document, address plan and firewall rule set in Git; network operations processes in the platform runbook |
| A4, A23 | Zones and segmentation firewall |
| A5, A6 | Developer network separate from User network |
| A7 | TLS everywhere, mTLS for control plane |
| A8, A9, A12, A18 | No internet route; only the mirror zone talks to the internet, through a P-A-P structure |
| A13–A15 | Network plan versioned in Git; firewall rules checked against it quarterly |
| A19 | Infrastructure services in their own zones (I1, I2) |
| A21 | Admin network split into A1–A5 |
| A32 | A1–A3 on physically separate switches |
| A27 | Network in the DR concept: site B mirrors the zones ([DR](04-technology-architecture.md#disaster-recovery)) |
| A24 | VLAN per hosted cluster in the User network |
| A33 | NetworkPolicy micro-segmentation |
