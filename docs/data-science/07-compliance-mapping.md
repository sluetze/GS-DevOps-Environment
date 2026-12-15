# DS-7 Compliance Mapping

Same legend as the [DevOps mapping](../07-compliance-mapping.md): **T** technically enforced, **E** evidence produced, **O** organisational, **P** partly met, **D** deviation (needs risk analysis and acceptance).

## Protection needs (A.2)

| Information | C | I | A |
|-------------|---|---|---|
| Raw production data (D3) | high – very high | high | high |
| Pseudonymised subset (D2) | high | high | normal |
| Anonymised data (D1) | normal – high | high | normal |
| Pseudonymisation keys (K) | very high | very high | high |
| Trained models | inherits data class; at least normal | high (feeds production decisions) | normal |
| Workbench session recordings | high | high | normal |

| Target object | C | I | A | Reason |
|---------------|---|---|---|--------|
| **Option A:** DS enclave cluster and replica | very high | high | high | D3 on the replica (maximum principle); in production domain |
| **Option B:** Data Science cluster | high | high | normal | D2; data can be provisioned again |
| **Option B:** Provisioning zone P-DP | very high | very high | normal | D3 in, K used; integrity of pseudonymisation |
| D2 VDI pool | high | high | normal | D2 on screen |
| Hub (unchanged) | high | very high | high | Now also controls the DS cluster (accumulation) |

The Data Science cluster is **high** for confidentiality, like the Development cluster, but holds a different kind of data. *H* requirements of APP.4.4, SYS.1.6 and NET.1.1 apply, as for the other hosted clusters.

## Modelling additions (A.3)

| Target object | Modules | Option |
|---------------|---------|--------|
| Data Science cluster / enclave cluster | APP.4.4, SYS.1.6, OPS.1.1.5 | A, B |
| RHCOS nodes incl. GPU nodes | SYS.1.1, SYS.1.3 | A, B |
| ODF in DS cluster | SYS.1.8 | B |
| OpenShift AI (dashboard, workbenches, pipelines, model registry) | APP.6, APP.3.1, APP.3.2 | A, B |
| Model registry and pipeline databases | APP.4.3 | A, B |
| Read replica with masked views | APP.4.3 | A |
| Data science process | CON.8, OPS.1.1.6 | A, B |
| Data protection | **CON.2** (now actively modelled, not only inherited) | A, B |
| Data transfer production → DS, airlock | **CON.9** | A (airlock), B |
| Deletion of datasets, crypto-erase | **CON.6** | A, B |
| Pseudonymisation keys | CON.1 | A, B |
| D2 VDI and clients | SYS.2.1 + OS module; for VDI also SYS.1.5 if virtualised | A, B |
| Segmentation for U5, D2, P-DP | NET.1.1, NET.3.2 | A, B |
| ML-specific threats | **no module** → BSI 200-3 [risk analysis](08-risk-analysis.md) | A, B |

Option A also requires the **production ISMS** to model the enclave with the same modules.

## Key requirements per option

| Req | Title | Option A | Option B (+B+) |
|-----|-------|----------|----------------|
| OPS.1.1.6.A11 (B) | Anonymised or pseudonymised test data | Masked views per project. **T/E** | Pseudonymised before leaving production; k/l report per dataset. **T/E** |
| OPS.1.1.6.A13 (S) | Test environment separate from production | **D**: development in production domain | Separate cluster and network; B+ runs only released jobs. **T** |
| OPS.1.1.6.A16 (H) | Vetting of testers with access to very sensitive data | Required (D3 in reach). **O** | Recommended for data stewards and provisioning operators. **O** |
| CON.2.A1 (B) | DSGVO, Standard Data Protection Model | DPIA, purpose-bound grants, query audit. **O/T** | DPIA, purpose-bound grants, minimisation by design. **O/T** |
| CON.6.A1, A.12 (B) | Deletion rules and procedures | Drop views and roles at expiry. **T/E** | Crypto-erase bucket, delete namespace, destroy K. **T/E** |
| CON.9.A1–A2 (B) | Allowed recipients, rules for information exchange | Airlock defines recipients. **T/O** | Provisioning only to approved project buckets; airlock. **T/O** |
| CON.9.A5 (S) | Remove residual information before transfer | Airlock checks, notebook output stripping. **T/E** | Same. **T/E** |
| CON.9.A8 (S) | Encryption and signature | Airlock signs exports. **T** | Dataset manifests and exports signed; TLS. **T** |
| CON.8.A6, A.20 (B) | External libraries and components | Fixed image package sets; pre-trained models via mirror. **T** | Dependency proxy; pre-trained models via mirror. **T** |
| CON.8.A10 (B) | Version control | Enclave Git, then GitLab after airlock. **T/P** | GitLab via airlock. **T** |
| APP.4.3.A3, A.16, A.18 (B/S) | DB hardening, encrypted connection, monitoring | Replica hardened, TLS, pgaudit to SIEM. **T/E** | Provisioning side only. **T/E** |
| APP.4.4.A14–A15 (H) | Dedicated nodes; separation at node/cluster level | Enclave cluster. **T** | Own hosted cluster, HCP pool C, tainted GPU and landing nodes. **T** |
| SYS.1.6.A26 (H) | Isolation of containers | Confidential containers. **T** | Kata; confidential containers for B+ job. **T** |
| OPS.1.1.4 (B) | Protection against malware | Pre-trained models scanned at import; no pickle. **T** | Same. **T** |
| OPS.1.1.5.A3, A11 | Logging | Session recording, query audit. **T/E** | Session recording, landing, airlock and provisioning records. **T/E** |

## TR-03185

| ID | Requirement (short) | Option A | Option B (+B+) |
|----|---------------------|----------|----------------|
| PROD.TEST.A.10 | Production data in tests protected; personal data at least pseudonymised | Masked views. P/T | Pseudonymised at source. T |
| PROD.TEST.A.11 | Test only in a dedicated test environment separated from production | **D** | T |
| USER.PM.C9 | Development, build and test environments separated | P | T |
| USER.PM.D.4 | Separation of duties | Data owner ≠ data scientist ≠ data steward; DS ≠ production admin. O/T | Same. O/T |
| PROD.DEV.G.1–G.3 | Third-party components from trusted sources, checked | Pre-trained models and packages via mirror zone. T | Same. T |
| PROD.DEV.I.3–I.4 | Build only from VCS; reproducible | Training in enclave is not hermetic. Model packaging is. P | Training pipelines from Git with dataset digests; packaging hermetic. T/P |
| PROD.DEV.L.1–L.2 | Inventory, SBOM | ML-BOM with dataset references. T | Same. T |
| PROD.REL.1 | Signed release | ModelCar signed by release signer. T | Same. T |
| PROD.FIX.A.4 | Monitor for vulnerabilities | Plus model drift and bias monitoring (TrustyAI). T/E | Same. T/E |

The new rows go into [`compliance/grundschutz-check.csv`](../../compliance/grundschutz-check.csv) for the chosen option once the ISB has decided. Training is reproducible only within limits (non-deterministic GPU kernels). Provenance therefore records inputs (code commit, image digest, dataset digest, hyperparameters) rather than claiming bit-for-bit reproducibility.
