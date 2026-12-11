# 8 Roadmap and Decisions

## Work packages (TOGAF E/F)

```mermaid
gantt
  dateFormat YYYY-MM
  axisFormat %m/%y
  section Foundation
  Mirror zone, PKI, HSM, Keycloak     :f1, 2027-01, 2M
  Admin network, Hub + GitOps + ACM   :f2, after f1, 2M
  section Platform
  Hosted clusters (services, build, dev, test) :p1, after f2, 2M
  ACS, Compliance + File Integrity Op :p2, after f2, 1M
  Logging to SIEM, OADP backup        :p3, after f2, 1M
  section Supply chain
  Quay, TAS, TPA, Conforma            :s1, after p1, 2M
  RHDH templates, Dev Spaces          :s2, after p1, 2M
  section Certification
  Grundschutz check, risk analysis    :c1, after s1, 1M
  Pilot project end to end            :c2, after s1, 2M
  Audit                               :milestone, after c2, 0d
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
| ADR-10 | Direct external OIDC on hosted clusters | OpenShift OAuth server in the HCP | Users never need to reach the control-plane network |
| ADR-11 | Two ingress shards on Services (`default` for people, `internal` for machines) | One ingress | Separate VIPs make separate firewall rules possible |

## Open points

- Confirm protection needs (*Schutzbedarfsfeststellung*) with the ISB; they decide which *H* requirements are mandatory.
- Bare metal or virtualised hosts (SYS.1.5 applies if virtualised).
- Hub sizing: number of HCP nodes depends on how many hosted control planes run in `HighlyAvailable` mode.
- Verify that Dev Spaces and Developer Hub work with direct external OIDC on the target versions. If they don't, publish only the Development cluster's OAuth route to the Developer network.
- Confirm the HCP publishing mode (Routes behind one router VIP per hosted cluster) for the target OpenShift version.
- Physical or VRF separation of the Admin network, decided by protection needs.
- Choose secret store and dependency proxy products.
- **Grundschutz++**: BSI certification under BSI-Standard 300-1 starts 1 January 2027. Re-map the [Compliance Mapping](07-compliance-mapping.md) once the new catalogue is final for this scope.
- Risk analysis per BSI-Standard 200-3 for modules not in the Kompendium (e.g. supply-chain signing).
