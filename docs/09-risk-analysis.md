# 9 Risk Analysis (BSI 200-3)

Covers what the Kompendium does not: Hosted Control Planes, Sigstore/TAS, SLSA provenance, and the Hub's accumulation effect. It also covers the requirements that are only partly met. This is a draft for the ISB. Management signs off on accepted risks.

Scale: frequency (F) and impact (I) each 1 = rare/limited, 2 = medium/considerable, 3 = frequent/existence-threatening. Risk = F × I. Treatment: **R** reduce, **A** accept, **T** transfer, **V** avoid.

## Risks

| ID | Scenario | Elementary threats | F | I | Risk | Treatment | Residual F×I | Decision |
|----|----------|--------------------|:-:|:-:|:----:|-----------|:-----:|----------|
| R1 | Attacker takes over the Hub and controls every cluster | G 0.23, G 0.28, G 0.30 | 2 | 3 | 6 | R: Admin sub-zones, PAW + bastion only, hardware MFA, four-eyes on Hub changes, ACS on Hub, no workloads on Hub | 1×3 | R |
| R2 | Hub or site is lost, so no cluster API is available | G 0.1, G 0.8, G 0.45 | 2 | 3 | 6 | R: HA Hub, hourly HCP backups, standby Hub at site B; running workloads keep running without the API | 1×2 | R, then A until site B is live |
| R3 | A Dev/Test control plane is compromised and attacks the Services/Build control planes on the same Hub nodes | G 0.28, G 0.30 | 2 | 3 | 6 | R: separate HCP node pools per trust level, NetworkPolicy per HCP namespace | 1×3 | R |
| R4 | Manipulated node joins a cluster (no attestation, APP.4.4.A17) | G 0.21, G 0.46 | 1 | 3 | 3 | R: secure boot, TPM-bound LUKS, BMC in OOB zone, File Integrity Operator, one-time Ignition tokens | 1×2 | **A** |
| R5 | Fulcio issues a certificate to a forged identity, or Rekor is tampered with | G 0.28, G 0.46 | 1 | 3 | 3 | R: Fulcio trusts only the Build cluster OIDC issuer; Fulcio CA key in HSM; Conforma pins issuer + subject; Rekor backups and consistency monitoring | 1×2 | R |
| R6 | Build pipeline is subverted, so provenance is forged | G 0.21, G 0.43 | 2 | 3 | 6 | R: hermetic builds; Chains signing key not mounted into tasks; pipeline definitions only from protected repo; Build cluster has no users | 1×3 | R |
| R7 | Release key is misused to sign unapproved software | G 0.19, G 0.43 | 1 | 3 | 3 | R: release signer only on Services security nodes; HSM role bound to signer; signs only after PO approval is recorded; alert on every signature | 1×2 | R |
| R8 | Malware enters through mirrored packages or images | G 0.39 | 2 | 3 | 6 | R: [import pipeline](10-policies.md#import-and-malware-scanning) with signature check, two scan engines, quarantine | 1×3 | R |
| R9 | Untrusted code in a Dev Spaces workspace escapes the container | G 0.28 | 2 | 2 | 4 | R: Kata sandboxed containers, separate cluster, egress firewall | 1×2 | R |
| R10 | Stale offline CVE feeds hide known vulnerabilities | G 0.28 | 2 | 2 | 4 | R: [daily feed import](10-policies.md#patching-and-vulnerability-feeds), alert above 48 h | 1×1 | R |
| R11 | Personal data in session recordings and activity logs is misused | G 0.14, G 0.19 | 1 | 2 | 2 | R: [CON.2 rules](10-policies.md#logging), works council agreement, restricted access | 1×1 | R |

```mermaid
quadrantChart
  title Residual risk
  x-axis Low frequency --> High frequency
  y-axis Low impact --> High impact
  quadrant-1 Act now
  quadrant-2 Watch
  quadrant-3 Accept
  quadrant-4 Reduce
  R1 Hub takeover: [0.2, 0.9]
  R2 Site loss: [0.25, 0.6]
  R3 HCP neighbour: [0.15, 0.85]
  R4 No attestation: [0.3, 0.55]
  R6 Build subversion: [0.35, 0.88]
  R8 Malware import: [0.25, 0.8]
  R10 Stale feeds: [0.2, 0.2]
```

## Accepted risks (management sign-off needed)

| ID | Why accepted | Review |
|----|--------------|--------|
| R4 | Remote attestation before join isn't available as a supported OpenShift feature for this setup. The compensating controls limit the impact. | Yearly, or when OpenShift adds attestation support |
| R2 (interim) | Until site B is live, a site loss stops all changes and builds. Running workloads continue. | At go-live of site B |
