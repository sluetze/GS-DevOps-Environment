# 8 Roadmap and Decisions

## Work packages (TOGAF E/F)

```mermaid
gantt
  dateFormat YYYY-MM
  axisFormat %m/%y
  section ISMS
  Protection needs sign-off, catalogue agreed with cert body :i1, 2027-01, 1M
  Policies (A.0) in force                    :i2, after i1, 2M
  section Foundation
  Mirror zone + import pipeline, PKI, HSM    :f1, 2027-01, 2M
  Admin zones A1-A5, staging Hub             :f2, after f1, 1M
  Hub + GitOps + ACM                         :f3, after f2, 1M
  section Platform
  Hosted clusters (services, build, dev, test) :p1, after f3, 2M
  ACS, Compliance + File Integrity Operator  :p2, after f3, 1M
  Logging, OADP backup                       :p3, after f3, 1M
  section Supply chain
  Quay, TAS, TPA, Conforma, release signer   :s1, after p1, 2M
  RHDH, Dev Spaces with Kata, Open VSX       :s2, after p1, 2M
  section Resilience
  Site B standby Hub, DR test                :r1, after s1, 2M
  section Certification
  Grundschutz-Check, risk analysis, impl. plan :c1, after s1, 2M
  Pilot project end to end                   :c2, after s1, 2M
  Internal audit, management review          :c3, after c2, 1M
  Certification audit                        :milestone, after c3, 0d
```

Dates are placeholders.

## Architecture decisions

| ID | Decision | Alternatives | Reason |
|----|----------|--------------|--------|
| ADR-01 | Four separate workload clusters (services, build, dev, test) | One cluster with namespaces | USER.PM.C9, APP.4.4.A15 at high protection need; smaller blast radius |
| ADR-02 | Disconnected / air-gapped install | Proxy to internet | CON.8.A6, P7; strongest control over inputs |
| ADR-03 | GitOps for all platform config | Manual `oc` changes | Change trace (USER.PATCH), rollback by revert |
| ADR-04 | Sigstore via TAS, release key in HSM | GPG keys on build server | PROD.REL.1, USER.PM.C6 |
| ADR-05 | Keycloak as single identity broker | Each tool on LDAP | One MFA point, ORP.4.A18 |
| ADR-06 | GitLab self-managed as SCM | Gitea, Bitbucket DC | Mature MR approvals, RHDH and Pipelines support; *to be confirmed* |
| ADR-07 | Compliance Operator BSI profiles as baseline | CIS only | Maps directly to APP.4.4 / SYS.1.6 |
| ADR-08 | Hosted Control Planes on a Hub cluster | Standalone control plane per cluster | Control plane only in the Admin network, workers only in the User network; one place to patch control planes |
| ADR-09 | Separate Admin, User and Developer networks; no Developer-to-Admin flow | Flat network with ACLs | NET.1.1.A4, A.21; admin access only via bastion |
| ADR-10 | Direct external OIDC (Keycloak) on hosted clusters. **Decided** | OpenShift OAuth server in the HCP | Users never need to reach the control-plane network |
| ADR-11 | Two ingress shards on Services (`default` for people, `internal` for machines) | One ingress | Separate VIPs make separate firewall rules possible |
| ADR-12 | Control-plane endpoints as Routes behind one VIP per hosted cluster. **Decided** | API as LoadBalancer, others on Hub ingress | One firewall rule per cluster; no shared Hub ingress |
| ADR-13 | Two HCP node pools on the Hub by trust level | One shared pool | APP.4.4.A14; risk R3 |
| ADR-14 | Standby Hub at site B, restore from OADP | Single site | APP.4.4.A19, DER.4; risk R2 |
| ADR-15 | Release signing on Services security nodes, not in the Build cluster | Signing in the build pipeline | Keeps the HSM out of reach of builds; risk R7 |
| ADR-16 | Kata sandboxed containers for all Dev Spaces workspaces | runc only | SYS.1.6.A26 at high protection need; risk R9 |

## Open points

- **ISB:** sign off the protection needs and the accepted risks (R4, R2 interim).
- **Certification body:** agree now whether the audit uses Kompendium 2023 or Grundschutz++ (BSI-Standard 300-1, certification from 1 January 2027).
- Complete the [Grundschutz-Check](../compliance/grundschutz-check.csv): every `open` row needs a status and a justification. The `open` rows plus owner, budget and date become the implementation plan (A.6).
- Fill in the evidence column of the [TR-03185 working paper](../compliance/tr-03185-evidence.csv) during the pilot.
- Write the tool selection records (secret store, dependency proxy, malware engines, GitLab).
- Works council agreement on session recording and activity logs.
- Verify that Dev Spaces and Developer Hub work with direct external OIDC on the target versions.
- Hub sizing: HCP pools A and B, at 3 nodes each, for `HighlyAvailable` control planes.
- Bare metal or virtualised hosts (SYS.1.5 applies if virtualised).
