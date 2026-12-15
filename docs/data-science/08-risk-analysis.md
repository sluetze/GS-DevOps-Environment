# DS-8 Risk Analysis (BSI 200-3)

The Kompendium 2023 has no module for machine learning or data science. This analysis covers the gaps for both options, using the same scale as the [DevOps risk analysis](../09-risk-analysis.md): frequency (F) and impact (I) 1–3, risk = F × I. Treatment: **R** reduce, **A** accept, **T** transfer, **V** avoid. It is a draft for the ISB and the DPO.

Background sources: BSI *AI Security Concerns in a Nutshell* (2023), BSI elementary threats G 0.1–G 0.47.

## Risks

| ID | Scenario | Elementary threats | A: F×I | B: F×I | Main treatment | A residual | B residual |
|----|----------|--------------------|:------:|:------:|----------------|:----------:|:----------:|
| D1 | Data scientist exfiltrates production data (screen, notebook output, model) | G 0.14, G 0.19 | 2×3 | 2×2 | VDI without clipboard/transfer, airlock with four-eyes, query audit (A), minimised subset (B) | 1×3 | 1×2 |
| D2 | Re-identification of pseudonymised data (linkage with other data, rare attribute combinations) | G 0.19, G 0.29 | 2×3 | 2×3 | Per-project keys, generalisation, k/l check, no external data in DS zone | 1×3 | 1×2 |
| D3 | Data science work damages production data or availability | G 0.40, G 0.45 | 2×3 | – | A: read replica, resource limits; B: avoided | 1×2 | **V** |
| D4 | Untrusted code (package, notebook, model) runs next to production data and moves laterally into production | G 0.39, G 0.28 | 2×3 | 1×2 | A: confidential containers, egress deny, fixed package set; B: data zone separate from production | 1×3 | 1×1 |
| D5 | Malicious pre-trained model (pickle code execution, backdoor) | G 0.39 | 2×3 | 2×3 | Import via mirror zone, safetensors/ONNX only, scan, signed ModelCar | 1×2 | 1×2 |
| D6 | Training data poisoning changes model behaviour in production | G 0.28, G 0.46 | 1×3 | 1×3 | Signed datasets with lineage, data quality checks, evaluation gate, TrustyAI drift and bias monitoring | 1×2 | 1×2 |
| D7 | Released model leaks training data (membership inference, model inversion) | G 0.19 | 2×2 | 2×2 | Airlock membership-inference test, model card, regularisation; model inherits data class | 1×2 | 1×2 |
| D8 | Data kept beyond purpose or expiry (copies in PVCs, backups, Git) | G 0.19, G 0.29 | 2×2 | 2×2 | Expiry automation, no dataset backups, notebook output stripping, Git push scanning | 1×1 | 1×1 |
| D9 | Pseudonymisation key K leaks | G 0.19, G 0.28 | 1×3 | 1×3 | K in production HSM/vault, per project, destroyed at project end; four-eyes for key admin | 1×2 | 1×2 |
| D10 | Approval process bypassed (data granted without data owner or DPO) | G 0.29 | 1×3 | 1×3 | Grants only from GitOps MR with required approver groups; recertification | 1×1 | 1×1 |
| D11 | Hosted control plane of the DS cluster compromised and used against other control planes on the Hub (R3 analogue) | G 0.28, G 0.30 | – | 1×3 | HCP pool C, NetworkPolicy per HCP namespace | – | 1×2 |
| D12 | Personal data of data scientists in session recordings misused | G 0.14, G 0.19 | 1×2 | 1×2 | Works council agreement, security purpose only, restricted access (as R11) | 1×1 | 1×1 |
| D13 | Compliance deviation: development in production not accepted by the auditor (OPS.1.1.6.A13, PROD.TEST.A.11) | G 0.29 | 2×3 | – | A: documented justification and equivalent controls; B: avoided | 2×2 | **V** |

```mermaid
quadrantChart
  title Residual risk - Option A vs Option B
  x-axis Low frequency --> High frequency
  y-axis Low impact --> High impact
  quadrant-1 Act now
  quadrant-2 Watch
  quadrant-3 Accept
  quadrant-4 Reduce
  A-D1 exfiltration: [0.2, 0.9]
  A-D4 lateral to prod: [0.25, 0.88]
  A-D13 audit deviation: [0.55, 0.6]
  A-D2 re-identification: [0.15, 0.82]
  B-D1 exfiltration: [0.22, 0.55]
  B-D2 re-identification: [0.18, 0.5]
  B-D5 malicious model: [0.28, 0.52]
  B-D11 HCP neighbour: [0.12, 0.6]
```

## Summary

- Option B **avoids** D3 and D13 and lowers D1, D2 and D4, because raw data and untrusted code never meet in production.
- D5, D6 and D7 are the same in both options. They are ML threats and are reduced by the supply-chain controls the DevOps Environment already has, extended to models.
- Option A keeps three residual risks at impact 3 (D1, D2, D4) plus the compliance deviation D13. Each needs management acceptance.

## Risks to accept (management sign-off needed)

| ID | Option | Why |
|----|--------|-----|
| D13 | A only | Deviation from OPS.1.1.6.A13 / PROD.TEST.A.11 by design |
| D1, D4 (residual impact 3) | A only | Raw production data and untrusted code share a domain |
| D2 (residual 1×2) | B | Pseudonymised data stays personal data. Re-identification risk is reduced, not removed. Reviewed per DPIA |
