# AgniSense AI — Machine Learning Data Pipeline & Governance Specification

> **MANDATORY SCIENTIFIC INTEGRITY STATEMENT:**  
> **No production model performance is claimed until an independently labelled evaluation dataset is available.**  
> Demonstration labels currently in the catalog are classified as `DEMO_SYNTHETIC` and are strictly quarantined from real-world model training and benchmark evaluations.

---

## 1. Data Sources & Provenance Tiers

Every feature utilized in the AgniSense AI classification pipeline is categorized into one of four auditable provenance tiers:

| Tier | Source Feed | Update Cadence | Key Observations |
| :--- | :--- | :--- | :--- |
| **A. Satellite Observation** | NASA FIRMS (VIIRS 375m / S-NPP, NOAA-20, NOAA-21) | ~12-hour overpasses | Lat/Lon coordinates, acquisition UTC datetime, Fire Radiative Power (MW), Brightness temperatures (I-4, I-5), solar day/night flag, detection confidence. |
| **B. Geospatial Infrastructure** | OpenStreetMap (OSM Overpass / PostGIS) | On-demand / Static cache | Proximity (km) to verified industrial facilities (refineries, petrochemical plants, chemical storage, steel mills, mining quarries), binary industrial boundary coincidence flag. |
| **C. Temporal Derived Context** | Historical Detection Catalog & Anomaly Engine | 7-day, 30-day, 90-day rolling windows | 7-day persistence, 30-day persistence, nighttime overpass ratio, baseline deviation multiple relative to historical weekly detection counts. |
| **D. Satellite Optical Context** | ESA WorldCover (10m) & Copernicus Sentinel-2 MSI | Static 2021 release / 5-day optical revisit | Land cover classification code (e.g. 50=built-up, 40=cropland, 10=tree cover), Normalized Difference Vegetation Index (NDVI). |

---

## 2. ML Feature Definitions & Transformations

| Feature Name | Dtype | Unit | Transformation / Formula | Valid Range | Missing Value Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `frp` | float | MW | Direct Fire Radiative Power | $[0.0, 2500.0]$ | Mandatory. Reject row if missing or negative. |
| `bright_ti4` | float | K | VIIRS I-4 brightness temperature | $[250.0, 450.0]$ | Mandatory. Reject row if outside physical range. |
| `bright_t31` | float | K | VIIRS I-5 brightness temperature | $[200.0, 400.0]$ | Optional. Nullable if sensor channel absent. |
| `bright_differential` | float | K | $T_{I4} - T_{I5}$ | $[-50.0, 200.0]$ | Optional. Computed only when both channels exist. |
| `confidence_encoded` | int | Ordinal | `'low'` $\to 0$, `'nominal'` $\to 1$, `'high'` $\to 2$ | $\{0, 1, 2\}$ | Default: 1 (nominal). |
| `daynight_encoded` | int | Binary | `'D'` $\to 0$, `'N'` $\to 1$ | $\{0, 1\}$ | Default: 0 (day). |
| `facility_distance_km` | float | km | Great-circle Haversine distance to nearest industrial facility | $[0.0, \infty)$ | If no facility within regional buffer, set to $99.0\text{ km}$. |
| `is_within_facility` | int | Binary | $\mathbb{I}(\text{distance} \le 0.5\text{ km})$ | $\{0, 1\}$ | 1 if within 500m facility envelope, else 0. |
| `persistence_7d` | int | Days | Active detection days in rolling 7-day window | $[0, 7]$ | Default: 1. |
| `persistence_30d` | int | Days | Active detection days in rolling 30-day window | $[0, 30]$ | Default: 1. |
| `night_ratio` | float | Ratio | $N_{\text{night}} / (N_{\text{day}} + N_{\text{night}})$ | $[0.0, 1.0]$ | Default: 0.0. Strong indicator of continuous routine flaring. |
| `baseline_deviation` | float | Ratio | $\text{Rate}_{\text{current}} / \max(\text{Mean}_{\text{baseline}}, 10^{-4})$ | $[0.0, 100.0]$ | Default: 1.0. Derived strictly from historical counts. |
| `land_cover_code` | int | Categorical | ESA WorldCover discrete classification code | $\{0, 10, \dots, 50\}$ | Default: 0 (unclassified). |
| `ndvi` | float | Index | $(B8 - B4) / (B8 + B4)$ | $[-1.0, 1.0]$ | Permitted null if cloud obscured or unavailable. |

---

## 3. Label Strategy for the Five Target Classes

To eliminate synthetic labels and establish true empirical ground truth for real-world model training, AgniSense AI defines the following legitimate public data sources:

```
                               Target Classes
                                     │
     ┌──────────────┬────────────────┼──────────────┬────────────────┐
     ▼              ▼                ▼              ▼                ▼
 GAS_FLARE   INDUSTRIAL_FIRE      MINING        AGRI_BURNING      WILDFIRE
     │              │                │              │                │
 NOAA VIIRS   US CSB / eMARS    Global Mining   ESA WorldCover     GWIS /
 Nightfire      Incident Data      Dataset       Class 40 + GFED  MCD64A1
 (VNF 3.0)     Spatial Match    (Maus et al.)      Crop Window   Burn Area
```

### Class 1: `GAS_FLARE`
- **Candidate Source**: **NOAA VIIRS Nightfire (VNF)** (Earth Observation Group / Colorado School of Mines; Elvidge et al.).
- **License / Accessibility**: Open public domain (NOAA / Colorado School of Mines).
- **Quality & Coverage**: Global coverage from 2012–present. Nighttime multi-spectral radiance curve fitting identifies upstream and downstream flare stacks with high radiometric precision.
- **FIRMS Alignment**: Direct spatial-temporal cross-match against VIIRS active fire detections within 375m pixel cells.

### Class 2: `INDUSTRIAL_FIRE`
- **Candidate Source**: Incident investigations from regulatory databases:
  - US Chemical Safety and Hazard Investigation Board (CSB) reports
  - European Major Accident Reporting System (eMARS / OECD)
  - Indian National Disaster Management Authority (NDMA) & Petroleum and Explosives Safety Organization (PESO) industrial incident registries
- **License / Accessibility**: Public government incident records.
- **Quality & Coverage**: Gold-standard event verification with exact facility names, GPS coordinates, and verified incident timelines.
- **FIRMS Alignment**: Spatially intersected with FIRMS pixels exceeding nominal facility baseline emissions during verified incident windows.

### Class 3: `MINING`
- **Candidate Source**: **Global Mining Data** (Maus et al., *Nature Scientific Data* 2020) and OpenStreetMap `landuse=quarry` / `industrial=mining`.
- **License / Accessibility**: Creative Commons CC-BY 4.0.
- **Quality & Coverage**: >35,000 verified open-pit mining, smelting, and coal extraction polygons globally.
- **FIRMS Alignment**: VIIRS hotspots falling directly inside vetted mining boundaries with moderate persistence and lower day-night discrepancy.

### Class 4: `AGRICULTURAL_BURNING`
- **Candidate Source**: **Global Fire Emissions Database (GFED4s / GFED5)** combined with ESA WorldCover cropland mask (Code 40) and seasonal harvest calendars (e.g. Punjab/Haryana post-monsoon paddy residue burning, Oct–Nov).
- **License / Accessibility**: Open academic access.
- **Quality & Coverage**: Regional cropland masks verified against optical Sentinel-2 post-burn surface charring.
- **FIRMS Alignment**: Detections on cropland parcels occurring in sharp, short-lived 1–2 day seasonal clusters with low persistence.

### Class 5: `WILDFIRE`
- **Candidate Source**: **Global Wildfire Information System (GWIS)** and MODIS/VIIRS Burned Area Product (**MCD64A1**).
- **License / Accessibility**: NASA Earthdata Open Access.
- **Quality & Coverage**: Global burned area polygons in forest, savannah, and shrubland biomes (WorldCover codes 10, 20, 30).
- **FIRMS Alignment**: Hotspot clusters displaying rapid perimeter expansion across contiguous forest canopy.

---

## 4. Label Provenance & Quarantine Rules

Each row in the dataset must specify:
1. `event_id`: Unique record identifier.
2. `source`: Sensor feed (e.g. `VIIRS_NOAA20_NRT`).
3. `source_event_id`: Deterministic external hash identifier.
4. `label_source`: Provenance category:
   - `REAL_VERIFIED`: Independent ground truth (NOAA VNF, CSB, GFED, etc.).
   - `DEMO_SYNTHETIC`: Presentation fixture.
   - `UNLABELED`: Real FIRMS observation lacking ground-truth confirmation.
5. `label_confidence`: Calibration certainty rating ($[0.0, 1.0]$).

> **MANDATORY QUARANTINE ENFORCEMENT:**  
> The dataset pipeline function `filter_valid_training_records(records, allow_synthetic=False)` will automatically reject any sample where `label_source == "DEMO_SYNTHETIC"`. Synthetic records are never permitted into training, validation, or test sets for claiming model accuracy.

---

## 5. Target Leakage Prevention Architecture

To preserve scientific validity, downstream decision variables and target labels are strictly prevented from contaminating the ML feature vectors:

```
Raw Telemetry (FIRMS, OSM, Sentinel-2)
          ↓
  Feature Engineering (features.py)
          ↓
  [Anti-Leakage Guard] ──> Raises TargetLeakageError if:
          │                  - risk_score / risk_level
          │                  - is_anomaly
          │                  - classification / classification_confidence
          │                  - shap_features / risk_contributions
          ▼
   Clean Feature Vector
          ↓
   XGBoost Model (Phase 4B)
          ↓
   ML Classification Output
          ↓
   Downstream Risk Engine (Phase 2)
```

**Forbidden Feature Blacklist:**
- `risk_score` / `risk_level`: Computed downstream by the Risk Engine; never an input feature.
- `is_anomaly`: Evaluated downstream by the Anomaly Engine; never an input feature.
- `classification` / `classification_confidence`: Target labels; never input features.
- `shap_features`: Local model explanations generated post-prediction.

---

## 6. Train / Validation / Test Generalization Strategy

A naive random split suffers from severe spatial and temporal leakage (e.g., satellite detections from the same flare stack 12 hours apart appearing in both training and testing sets, resulting in artificially inflated accuracy).

To prevent this, AgniSense AI implements two leak-free partitioning strategies:

### Strategy A: Grouped Spatial Split (Default)
- **Grouping Key**: `facility_id` (or $0.1^\circ \times 0.1^\circ$ spatial grid cluster for rural events).
- **Split Ratio**: 70% Train, 15% Validation, 15% Test.
- **Guarantee**: Entire industrial facilities and spatial clusters are assigned exclusively to a single split partition. The test set tests model generalization to **unseen industrial locations**.

### Strategy B: Sequential Temporal Split
- **Ordering Key**: Acquisition UTC datetime (`acq_datetime`).
- **Split Ratio**: Historical Past (Train) $\to$ Intermediate Window (Validation) $\to$ Future Window (Test).
- **Guarantee**: Prevents future observations from leaking into the training envelope. The test set tests model generalization across **seasonal and temporal shifts**.

---

## 7. Segregated Datasets & Training Feasibility (Phase 4A.2 Status)

Phase 4A.2 substantially expanded real historical observations across 2020–2025 and 6 geographic regions (Gujarat, Maharashtra, Odisha, Jharkhand, Chhattisgarh, Central Satpura Range).

### 7.1 Segregated Dataset Architecture
The pipeline exports 5 segregated CSV files under `backend/data/training/processed/`:
1. `dataset_all.csv`: All 67 processed real observations spanning 2020-06-03 to 2026-02-10 (~5.7 years, 2078 days).
2. `dataset_reference_labels.csv`: 60 observations matched to independent scientific reference catalogs (VNF 3.0, DISHA/PESO industrial incident registry, Maus et al. mining basins, MCD64A1 burned areas).
3. `dataset_evaluation_ready.csv`: 57 non-conflicted reference records certified for benchmark evaluation (`is_evaluation_ready() == True`).
4. `dataset_weak_labels.csv`: 4 agricultural burning observations flagged via seasonal cropland heuristics (exploratory training only, never in test set).
5. `dataset_conflicted.csv`: 3 observations with multi-reference overlaps (quarantined).

### 7.2 Independent Class Counts (Evaluation-Ready)
- **`GAS_FLARE`**: 25 evaluation-ready observations
- **`MINING`**: 15 evaluation-ready observations
- **`WILDFIRE`**: 9 evaluation-ready observations
- **`INDUSTRIAL_FIRE`**: 8 evaluation-ready observations
- **`AGRICULTURAL_BURNING`**: 0 evaluation-ready observations (4 weak labels)

### 7.3 Model Scope Recommendation for Phase 4B
- **Option A (5-Class Model)**: **NOT FEASIBLE**. We strictly refuse to manufacture ground truth for agricultural burning until a farm-level satellite registry is acquired.
- **Option B (4-Class Model)**: **MARGINALLY FEASIBLE**. Usable for exploratory multi-class experiments with strict tree regularization (`max_depth <= 3`).
- **Option C (Binary Model: GAS_FLARE vs NON_FLARE)**: **RECOMMENDED**. Highly balanced (25 flaring vs 32 non-flaring observations), physically separable, and benchmark-ready.

**Phase 4B Readiness Verdict**: **READY FOR BINARY (OPTION C) & REGULARIZED 4-CLASS (OPTION B) EXPERIMENTS.**

