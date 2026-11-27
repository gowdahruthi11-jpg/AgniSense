# Model Card — AgniSense AI Thermal Event Classifier (Phase 4B)

## 1. Model Details
- **Model Name**: AgniSense AI Thermal Classifier (`AgniSenseXGBClassifier`)
- **Model Version**: `1.0.0-phase4b`
- **Architecture**: Gradient Boosted Decision Trees (`xgboost.XGBClassifier`)
- **Framework Versions**: Python 3.14.7, XGBoost 3.4.1, Scikit-Learn 1.9.1
- **Model Artifacts**:
  - Binary Classifier: [`backend/models/xgboost/model_binary.json`](file:///c:/Users/Acer/Desktop/Hrit/backend/models/xgboost/model_binary.json)
  - 4-Class Classifier: [`backend/models/xgboost/model_multiclass.json`](file:///c:/Users/Acer/Desktop/Hrit/backend/models/xgboost/model_multiclass.json)
  - Machine-Readable Metrics: [`backend/models/xgboost/evaluation.json`](file:///c:/Users/Acer/Desktop/Hrit/backend/models/xgboost/evaluation.json)
- **Status & Classification**: **PRELIMINARY RESEARCH / HACKATHON PROTOTYPE**

---

## 2. Intended Use & Scope
- **Intended Use**:
  - Classifying NASA FIRMS active thermal anomalies into industrial combustion categories to filter out routine background flaring and open-pit mining from high-priority emergencies.
  - Benchmarking machine learning against deterministic physical baselines for industrial fire detection.
- **Non-Intended / Out-of-Scope Uses**:
  - Autonomous dispatch of emergency response units without human verification.
  - Life-safety critical decisions relying solely on model predictions.
  - Agricultural crop residue burning detection (class is currently uncertified and quarantined).

---

## 3. Training & Evaluation Data
- **Dataset File**: `backend/data/training/processed/dataset_evaluation_ready.csv`
- **Dataset Version**: 2.0.0 (SHA-256: `9974914e1875549a1424afd10e402c18d18060ce3fb46c8431bcfb57781536dd`)
- **Total Certified Reference Records**: 57 observations
- **Temporal Coverage**: 2020-06-03 to 2026-02-10 (2,078 days / ~5.7 years)
- **Geographic Coverage**: 6 regions across India (Gujarat Industrial Belt, Maharashtra Industrial Belt, Odisha Mining & Forest Belt, Jharkhand Coal Basin, Chhattisgarh Mining Belt, Central Satpura Forest Range).
- **Label Provenance**: 100% `REFERENCE_LABEL` from peer-reviewed scientific catalogs (NOAA VNF 3.0, DISHA/PESO industrial incident reports, Maus et al. global mining footprints, MODIS MCD64A1 burned areas). Zero synthetic demo records. Zero weak crop labels.

---

## 4. Input Features (15 Validated Features)
1. `latitude` (WGS84 deg N)
2. `longitude` (WGS84 deg E)
3. `frp` (Fire Radiative Power, MW)
4. `bright_ti4` (VIIRS I-4 brightness temperature, K)
5. `bright_t31` (VIIRS I-5 brightness temperature, K; handled natively via XGBoost NaN support)
6. `bright_differential` ($T_{I4} - T_{I5}$, K)
7. `confidence_encoded` (Ordinal: low=0, nominal=1, high=2)
8. `daynight_encoded` (Binary: D=0, N=1)
9. `facility_distance_km` (Haversine distance to nearest OSM industrial asset)
10. `is_within_facility` (Binary flag: distance $\le 0.50\text{ km}$)
11. `persistence_7d` (Active detection days in 7d window, strictly $t < T$)
12. `persistence_30d` (Active detection days in 30d window, strictly $t < T$)
13. `night_ratio` (Night overpass ratio in 30d window, strictly $t < T$)
14. `baseline_deviation` (Surge multiple above historical facility mean, strictly $t < T$)
15. `land_cover_code` (ESA WorldCover 10m discrete class code)

*Forbidden Leakage Columns Strictly Excluded*: `risk_score`, `risk_level`, `is_anomaly`, `classification`, `classification_confidence`, `shap_features`, `risk_contributions`.

---

## 5. Primary Experiment: Binary Gas Flare Classification

- **Target**: `GAS_FLARE` (Class 1, 25 records) vs `NON_FLARE` (Class 0, 32 records: `MINING` 15, `WILDFIRE` 9, `INDUSTRIAL_FIRE` 8).
- **Partitioning Strategy**: `GroupedSpatialSplitter` (seed=42). Zero spatial group leakage across train, val, and test.
- **Partition Counts**: Train = 36 (15 groups), Val = 8 (3 groups), Test = 13 (3 groups).
- **Held-Out Test Performance**:
  - **Accuracy**: **0.9231**
  - **Precision**: **1.0000**
  - **Recall**: **0.7500**
  - **F1-Score**: **0.8571**
  - **ROC-AUC**: **1.0000** | **PR-AUC**: **1.0000**
  - **Confusion Matrix**: `[[9, 0], [1, 3]]` (9 true negatives, 3 true positives, 1 false negative, 0 false positives)
  - **Test Support**: Total = 13 (`GAS_FLARE`: 4, `NON_FLARE`: 9)
- **Head-to-Head Comparison with Deterministic Physical Baseline**:
  - *Baseline Rule*: `daynight == 1 AND facility_distance_km <= 1.0 AND bright_ti4 >= 350.0K`
  - *Baseline Test Accuracy*: 1.0000 | F1: 1.0000 | Precision: 1.0000 | Recall: 1.0000
  - *Scientific Finding*: The simple deterministic physical heuristic performs slightly better than the small-sample tree model (1.0000 vs 0.8571 F1) because continuous routine flaring exhibits extreme spatial-temporal regularity near known refinery flare stacks.

---

## 6. Secondary Experiment: 4-Class Multi-Classification (Limited Data)

- **Target Classes**: `GAS_FLARE` (25), `MINING` (15), `WILDFIRE` (9), `INDUSTRIAL_FIRE` (8).
- **Excluded**: `AGRICULTURAL_BURNING` (quarantined due to lack of independent farm-level satellite registry).
- **Regularization**: `max_depth = 3`, `min_child_weight = 2`, `subsample = 0.85`, `colsample_bytree = 0.85`.
- **Partition Counts**: Train = 33 (14 groups), Val = 12 (3 groups), Test = 12 (4 groups).
- **Held-Out Test Performance**:
  - **Accuracy**: **1.0000**
  - **Macro F1**: **1.0000**
  - **Weighted F1**: **1.0000**
  - **Support per Class**: `GAS_FLARE` = 4, `MINING` = 3, `WILDFIRE` = 1, `INDUSTRIAL_FIRE` = 4 (Total = 12).
  - *Note on Multi-Class Metrics*: While test accuracy is 100% on this held-out split, the sample size (12 test observations) means confidence intervals are wide. This experiment is classified strictly as **EXPERIMENTAL / PRELIMINARY RESEARCH**.

---

## 7. Known Limitations & Potential Failure Modes
1. **Sample Size**: 57 evaluation-ready observations across 5.7 years reflects the rarity of verified industrial accidents and strict scientific filtering.
2. **Missing Agricultural Burning**: Cannot evaluate agricultural burning until an independent satellite registry (e.g. IARI CREAMS) is ingested.
3. **Probability Calibration**: Not performed due to limited validation sample size; model outputs raw softmax probabilities rather than calibrated posterior likelihoods.
4. **False Negatives on Flare Ignition**: Intermittent off-gas combustion with lower thermal signatures can be missed by the model.

---

## 8. Reproducibility
- To reproduce the exact training run and metrics:
  ```bash
  backend\venv\Scripts\python backend/scripts/train_xgboost.py
  ```
- Random seed: `42`
