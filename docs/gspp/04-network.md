# 4 Network

TOGAF phase D. Grundschutz++ practices ARCH.2 to ARCH.6.

```mermaid
flowchart TB
  NET((Internet)) -- X1 --> M1[M1 Import zone<br/>P-A-P]
  PRD[Production]
  subgraph DEVN[Developer network]
    D1[D1 Workstations]
    D2[D2 VDI for<br/>data science]
  end
  subgraph USER[User network]
    U2[U2 Build]
    U3[U3 Development]
    U4[U4 Test]
    U5[U5 Data Science]
    U1[U1 Services]
  end
  subgraph ADMIN[Admin network]
    subgraph REACH[Reachable by clusters]
      A4[A4 Control-plane endpoints]
      A5[A5 Logging]
    end
    subgraph CLOSED[Reachable by admins only]
      A1[A1 Admin access<br/>bastion] --> A2[A2 Hub] & A3[A3 Out-of-band]
    end
  end
  I2[(I2 HSM)]
  SOC[SIEM / SOC]

  M1 --> U1
  PRD -- X2 landing --> U5
  PRD -- X3 pull releases --> U1
  D1 --> U1 & U3 & U4
  D2 --> U1 & U5
  U2 & U3 & U4 & U5 --> U1
  USER -- API and logs --> REACH
  U1 -- signer only --> I2
  A5 -- X4 --> SOC
```

## Zones

| Zone | Contents | Separation |
|---|---|---|
| A1, A2, A3 | Admin access, Hub, out-of-band management | Own switches (ARCH.2.2.7, ARCH.2.2.11) |
| A4, A5 | Control-plane endpoints, log intake | Own VLANs. The only admin zones that clusters can reach. |
| U1 to U5 | Workers and ingress of one hosted cluster each | One VLAN per cluster (ARCH.2.1) |
| D1, D2 | Workstations, VDI | ARCH.2.2.3 |
| I1, I2 | Basic services (AD, DNS, NTP, PKI), HSM | Own zones |
| M1 | Import zone with proxy, scanners and quarantine | DMZ with P-A-P (ARCH.2.2.6, ARCH.5.1.11) |

## Allowed flows

Everything else is denied (ARCH.2.2). A new row needs approval by the ISB and the network team (ASST.4.1).

| # | From | To | Purpose |
|---|---|---|---|
| F1 | A1 | A2, A3, U1–U5 | Administration through the bastion |
| F2 | U1–U5 | A4, own endpoint and agent endpoint | Kubernetes API, tunnel, ACM and ACS agents |
| F3 | U1–U5, A2 | A5 | Logs |
| F4 | U2–U5 | U1, internal ingress | Git, registry, dependency proxy, signing |
| F5 | U1 | U2 | Webhook that starts a build |
| F6 | D1 | U1, U3, U4 | User interfaces |
| F7 | D2 | U1, U5 | User interfaces for data science |
| F8 | U1, signer and Fulcio only | I2 | Signing |
| F9 | All zones | I1 | DNS, NTP, PKI; directory for Keycloak and bastion only |
| F10 | M1 | U1 | Approved imports |
| F11 | A2, U1 | Site B | Encrypted backups |
| X1 | M1 | Internet | Allow-listed import sources |
| X2 | Production | U5, landing service | Signed data sets, one way |
| X3 | Production | U1, release registry | Pull of signed releases |
| X4 | A5 | SOC | Security events |

## Key properties

- **No cluster has a route to the internet** (ARCH.5.2). Only the import zone resolves external names (ARCH.5.1.9).
- **Data Science has no path to production.** Data is pushed in through X2. Models leave only as releases through X3.
- **Data Science has no path to Build, Development or Test**, so production-derived data cannot spread there (ARCH.2.2.8).
- **Workers open every connection to the control plane.** The Hub starts none into the User network.
- **Management interfaces are only in A1 to A3** (ARCH.5.1.6). SSH works only from A1 (KONF.4.4).
- **No workstation can reach A4.** Users log in to hosted clusters through Keycloak and run `oc` inside a workspace.

## Inside a cluster

| Object | Rule |
|---|---|
| AdminNetworkPolicy | Blocks traffic between projects; allows DNS and monitoring |
| NetworkPolicy | Default deny; each workload lists its peers (ARCH.2.3) |
| EgressFirewall and EgressIP | Each project reaches only listed targets from its own address |
| Ingress | One controller for people, one for machines; TLS only |

GitOps compares policies with Git every day. The network team compares firewall rules every quarter (ARCH.2.6).
