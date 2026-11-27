# AgniSense AI — ESA WorldCover Re-Enrichment & Categorical Candidate Experiment Report (Phase 7C)

**Date**: 2026-09-12  
**Status**: COMPLETED — EXPERIMENTAL CANDIDATE ONLY (STRICTLY ISOLATED)  
**Classification**: Preliminary Research / Hackathon Prototype  
**Audience**: ML Engineering, Remote Sensing Science, Operations  

---

## 1. Executive Summary

Following the Phase 7B audit—which revealed that 84.2% of historical training records used a `0` missing placeholder and that the frozen Phase 4B XGBoost models never utilized `land_cover_code` in any decision tree split—**Phase 7C** executed a controlled, isolated candidate experiment.

We constructed an immutable re-enriched candidate evaluation dataset using authentic **ESA WorldCover 10m 2021 v200** point samples and trained isolated candidate models utilizing XGBoost 3.4.1's native categorical splitting (`enable_categorical=True`). We then executed repeated group-aware spatial evaluations across 5 canonical seeds (`[42, 123, 456, 789, 2026]`) to measure the empirical impact on model discrimination, stability, and feature utilization.

### Key Empirical Findings
1. **Activation of Land-Cover Splits**: In the frozen Phase 4B baseline, `land_cover_code` was utilized in **0.0% of decision splits** (weight=0, gain=0.0). In the categorical candidate model, `land_cover_code` is actively selected in **80.0% of seeds** (mean weight: 3.40, max gain: 2.9346 in binary; mean weight: 4.40, max gain: 0.9279 in multiclass).
2. **Predictive Performance Parity**:
   - **Binary (5-seed mean)**: Candidate F1 is `0.6047 ± 0.4218` (Frozen: `0.6199 ± 0.4332`), ROC-AUC is `0.9200 ± 0.1789` (Frozen: `0.9200 ± 0.1789`), PR-AUC is `0.9321 ± 0.1517` (Frozen: `0.9321 ± 0.1517`).
   - **Multiclass (5-seed mean)**: Candidate Accuracy is `0.8636 ± 0.1276` and Macro F1 is `0.8261 ± 0.1601`, matching the frozen baseline across all 5 seeds.
3. **Physical Baseline Dominance**: The deterministic Planck physical flare heuristic achieved **1.0000 Accuracy and 1.0000 F1 across all 5 seeds**, outperforming both the frozen and candidate ML models due to the fundamental physical distinctiveness of gas flaring temperatures.
4. **Policy Determination**: Candidate models will remain in `backend/models/xgboost/candidates/worldcover_categorical/` for research traceability and **will NOT be promoted to production**.

---

## 2. Evidence-Based Answers to Core Research Questions

### Q1: Does genuine WorldCover improve binary or multiclass classification performance?
**Answer**: No significant performance delta was observed. Binary F1 shifted marginally from `0.6199` to `0.6047`, while Multiclass Accuracy (`0.8636`) and Macro F1 (`0.8261`) remained identical. Because gas flares are primarily distinguished by extreme radiant heat (`bright_ti4`, `frp`, `bright_differential`) and facility proximity (`facility_distance_km`), land-cover provides secondary corroboration rather than primary separation.

### Q2: Does native categorical handling enable XGBoost to split on `land_cover_code`?
**Answer**: **Yes, conclusively.** When formatted with `pd.CategoricalDtype(categories=[10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100], ordered=False)` and trained with `enable_categorical=True`, XGBoost splits on categorical subsets without numeric magnitude bias. `land_cover_code` split utilization increased from **0% to 80%** across both binary and multiclass models.

### Q3: How does candidate performance compare against the deterministic physical heuristic?
**Answer**: The deterministic Planck heuristic (`daynight == 1 AND facility_distance_km <= 1.0 AND bright_ti4 >= 350.0K`) achieves **1.0000 across all metrics and all seeds**. ML models suffer from variance across spatial holdouts due to the limited number of spatial clusters ($N=21$ clusters, $N=57$ records).

### Q4: What is the distribution and gain of `land_cover_code` across multiple spatial seeds?
**Answer**:
- **Binary**:
  - Seeds with splits: `[42, 123, 789, 2026]` (4/5 seeds, 80%)
  - Mean Gain: `1.8197` (Max: `2.9346` in seed 2026)
  - Mean Weight: `3.40` splits per model
- **Multiclass**:
  - Seeds with splits: `[123, 456, 789, 2026]` (4/5 seeds, 80%)
  - Mean Gain: `0.3714` (Max: `0.9279` in seed 2026)
  - Mean Weight: `4.40` splits per model

### Q5: Are candidate models production-ready or hackathon/research prototype only?
**Answer**: **Strictly Preliminary Research / Hackathon Prototype.** The candidate models cannot be considered production-ready due to small sample size ($N=57$), geographic concentration in Indian industrial corridors, and reliance on 2021 land cover rasters.

### Q6: What are the explicit risks of deploying candidate models vs retaining frozen baseline?
**Answer**:
- **Schema & Serialization Risks**: The live FastAPI runtime and inference schema expect continuous float values; switching to native categorical dtype in production introduces deserialization risks if unaligned data types are passed.
- **Predictive Instability**: Seed 789 yields binary F1=0.0 in both models due to extreme spatial holdouts where training clusters fail to generalize to novel test facilities.
- **Audited Provenance**: Retaining the frozen baseline preserves verified benchmark stability while documenting candidate findings transparently.

---

## 3. Dataset Re-Enrichment & Provenance Audit

### Dataset Identity & Integrity
| Dataset Role | File Path | Records | Spatial Groups | SHA-256 Checksum |
| :--- | :--- | :--- | :--- | :--- |
| **Source / Frozen** | `backend/data/training/processed/dataset_evaluation_ready.csv` | 57 | 21 | `9974914e1875549a1424afd10e402c18d18060ce3fb46c8431bcfb57781536dd` |
| **Candidate** | `backend/data/training/processed/dataset_evaluation_ready_worldcover_reenriched.csv` | 57 | 21 | `620730218a8d5fb705e9b7de866de368aee4ad6ef13f44c114ae0f3062661ce5` |
| **Provenance Sidecar**| `backend/data/training/manifests/worldcover_reenrichment_provenance.json` | 57 lookups | 21 | Complete spatial & tile audit |

### Land-Cover Distribution Comparison
| Value | Land-Cover Class | Source Count | Source % | Re-Enriched Count | Re-Enriched % | Provenance Status |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `0` | Missing / Unlinked Placeholder | 48 | 84.21% | **0** | **0.00%** | **ELIMINATED** |
| `10` | Tree cover | 9 | 15.79% | 20 | 35.09% | Authentic ESA WorldCover 10m |
| `30` | Grassland | 0 | 0.00% | 1 | 1.75% | Authentic ESA WorldCover 10m |
| `40` | Cropland | 0 | 0.00% | 5 | 8.77% | Authentic ESA WorldCover 10m |
| `50` | Built-up | 0 | 0.00% | 16 | 28.07% | Authentic ESA WorldCover 10m |
| `60` | Bare / sparse vegetation | 0 | 0.00% | 6 | 10.53% | Authentic ESA WorldCover 10m |
| `80` | Permanent water bodies | 0 | 0.00% | 6 | 10.53% | Authentic ESA WorldCover 10m |
| `95` | Mangroves | 0 | 0.00% | 3 | 5.26% | Authentic ESA WorldCover 10m |
| **Total**| — | **57** | **100.0%** | **57** | **100.0%** | **100% Deterministic Point Lookups** |

---

## 4. Robustness Benchmark & Direct Comparative Tables

Evaluations conducted across 5 fixed random seeds (`[42, 123, 456, 789, 2026]`) using leak-free GroupedSpatialSplitter (70% train, 15% validation, 15% test).

### Primary Binary Classification (GAS_FLARE vs NON_FLARE)
| Metric | Frozen Model (Phase 4B) | WorldCover Candidate (Phase 7C) | Deterministic Planck Heuristic |
| :--- | :---: | :---: | :---: |
| **Accuracy** | 0.8219 ± 0.1826 | 0.8053 ± 0.1755 | **1.0000 ± 0.0000** |
| **Precision**| 0.6667 ± 0.4249 | 0.6429 ± 0.4165 | **1.0000 ± 0.0000** |
| **Recall**   | 0.6000 ± 0.4541 | 0.6000 ± 0.4541 | **1.0000 ± 0.0000** |
| **F1 Score** | 0.6199 ± 0.4332 | 0.6047 ± 0.4218 | **1.0000 ± 0.0000** |
| **ROC-AUC**  | 0.9200 ± 0.1789 | 0.9200 ± 0.1789 | N/A (Rule-based) |
| **PR-AUC**   | 0.9321 ± 0.1517 | 0.9321 ± 0.1517 | N/A (Rule-based) |

### Secondary 4-Class Classification
| Metric | Frozen Model (Phase 4B) | WorldCover Candidate (Phase 7C) | Delta |
| :--- | :---: | :---: | :---: |
| **Accuracy**   | 0.8636 ± 0.1276 | 0.8636 ± 0.1276 | 0.0000 |
| **Macro F1**   | 0.8261 ± 0.1601 | 0.8261 ± 0.1601 | 0.0000 |
| **Weighted F1**| 0.8261 ± 0.1623 | 0.8261 ± 0.1623 | 0.0000 |

### Per-Seed Binary Breakdown
| Seed | Frozen F1 | Candidate F1 | Candidate WC Gain | Split Utilization |
| :---: | :---: | :---: | :---: | :---: |
| **42** | 0.8571 | 0.8571 | 2.6359 | **Active** |
| **123** | 1.0000 | 1.0000 | 1.9170 | **Active** |
| **456** | 0.3333 | 0.3333 | 0.0000 | Inactive |
| **789** | 0.0000 | 0.0000 | 1.6111 | **Active** |
| **2026**| 0.9091 | 0.8333 | 2.9346 | **Active** |

---

## 5. Artifact & Code Isolation Manifest

All Phase 7C candidate artifacts are strictly isolated in non-production locations:

```
backend/
├── data/
│   └── training/
│       ├── manifests/
│       │   └── worldcover_reenrichment_provenance.json     # [NEW] Re-enrichment audit sidecar
│       └── processed/
│           ├── dataset_evaluation_ready.csv               # [FROZEN] Unchanged
│           └── dataset_evaluation_ready_worldcover_reenriched.csv # [NEW] Candidate dataset
├── models/
│   └── xgboost/
│       ├── model_binary.json                              # [FROZEN] Production baseline
│       ├── model_multiclass.json                          # [FROZEN] Production baseline
│       ├── evaluation.json                                # [FROZEN] Benchmark v1
│       ├── robustness_evaluation.json                     # [FROZEN] Robustness v1
│       └── candidates/
│           └── worldcover_categorical/                    # [NEW] Isolated candidate directory
│               ├── model_binary_worldcover.json           # Candidate binary model
│               ├── model_multiclass_worldcover.json       # Candidate multiclass model
│               ├── training_metadata.json                 # Candidate hyperparams
│               ├── evaluation.json                        # Seed 42 benchmark
│               └── robustness_evaluation.json             # 5-seed repeated robustness
├── app/
│   └── ml/
│       └── candidate_train.py                             # [NEW] Candidate training pipeline
├── scripts/
│   ├── generate_worldcover_reenriched_dataset.py          # [NEW] Re-enrichment generation
│   ├── train_candidate_worldcover.py                      # [NEW] Seed 42 training CLI
│   └── evaluate_candidate_robustness.py                   # [NEW] 5-seed robustness CLI
└── tests/
    └── test_candidate_experiment.py                       # [NEW] 6 unit tests (all passing)
```

---

## 6. Recommendations & Next Steps

1. **Retain Frozen Baseline in Production**: Continue serving `model_binary.json` and `model_multiclass.json` through the FastAPI endpoints.
2. **Deterministic Heuristic Primacy**: In operational alerts, maintain high reliance on the deterministic Planck heuristic for gas flare confirmation.
3. **Future Retraining Preconditions**:
   - Expansion of reference ground-truth observations to $>200$ across diverse continents.
   - Incorporation of multi-temporal Sentinel-2 MSI bands for high-resolution validation before considering any replacement of production models.
