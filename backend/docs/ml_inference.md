# AgniSense AI — Machine Learning Inference API Documentation (Phase 4D)

---

## 1. Executive Summary & Scientific Status

This document provides the technical specification for the **AgniSense AI Machine Learning Inference API (Phase 4D)**.
The inference API exposes the Phase 4B trained XGBoost classifiers and the Phase 4C TreeSHAP explainer through secure, validated FastAPI endpoints, unified with the Phase 2 deterministic risk and anomaly engines.

> [!IMPORTANT]
> **Model Classification**: **`PRELIMINARY RESEARCH / HACKATHON PROTOTYPE`**  
> **Operational Warning**: The XGBoost models are preliminary research models trained on a small evaluation dataset (57 certified observations across 21 spatial groups). API exposure does **NOT** imply production readiness.  
> **Baseline Benchmark Notice**: The deterministic physical Planck heuristic ($\text{night} \land \text{proximity} \le 1\text{ km} \land T_{\text{I4}} \ge 350\text{ K}$) currently matches or outperforms the binary XGBoost classifier on spatial holdout evaluations ($\mu_{\text{F1}} = 1.0000$ vs $\mu_{\text{F1}} = 0.6199$).

---

## 2. Fundamental Architectural Separation: 4 Distinct Concepts

AgniSense AI strictly distinguishes four separate analytical dimensions. They operate in different mathematical spaces and answer fundamentally different questions:

```
                  NASA FIRMS / VIIRS HOTSPOT
                              ↓
                  15-FEATURE VECTOR (X)
                              ↓
       ┌──────────────────────┼──────────────────────┐
       │                      │                      │
       ▼                      ▼                      ▼
  XGBoost ML           Deterministic          Deterministic
  Classifier            Risk Engine           Anomaly Engine
 (Probability)          (0–100 Score)        (Baseline Ratio)
       │                      │                      │
       ▼                      ▼                      ▼
Class Assignment        Incident Threat        Operational Surge
       │
       ▼
    TreeSHAP
  Explainability
       │
       ▼
Why this classification?
```

| Dimension | Engine | Output Range | Mathematical Meaning | Question Answered |
| :--- | :--- | :---: | :--- | :--- |
| **Classification Probability** | XGBoost (`model_*.json`) | $[0.0, 1.0]$ | Calibrated model likelihood across historical correlation patterns | *"What type of thermal event is this?"* |
| **TreeSHAP Attribution** | `AgniSenseSHAPExplainer` | $(-\infty, +\infty)$ | Log-odds margin shift ($\Delta \text{logit}$) | *"Why did the trees assign this classification?"* |
| **Operational Risk Score** | `calculate_deterministic_risk` | $[0, 100]$ | Bounded weighted multi-factor threat level | *"How urgent is operational response?"* |
| **Anomaly Status** | `evaluate_event_anomaly` | Baseline Multiple | Ratio of observed FRP to historical mean ($t < T$) | *"Is this facility operating abnormally?"* |

> **Non-Negotiable Rule**: Classification probability $\neq$ Risk score $\neq$ SHAP attribution $\neq$ Anomaly score. They are never mixed, summed, or conflated.

---

## 3. Exact 15-Feature Schema & Order

The inference API enforces **exact canonical ordering** for the 15 features approved in Phase 4A. Extra, unknown, or out-of-order dictionary keys are rejected with HTTP 422 (`extra = "forbid"`):

| Index | Feature Name | Type | Physical Bounds / Allowed Values | Description |
| :---: | :--- | :---: | :---: | :--- |
| **1** | `latitude` | `float` | $[-90.0, +90.0]$ | WGS84 latitude coordinate |
| **2** | `longitude` | `float` | $[-180.0, +180.0]$ | WGS84 longitude coordinate |
| **3** | `frp` | `float` | $[0.0, 2500.0]$ | Fire Radiative Power (MW) |
| **4** | `bright_ti4` | `float` | $[200.0, 500.0]$ | VIIRS I-4 375m brightness temperature (Kelvin) |
| **5** | `bright_t31` | `float` | $[150.0, 400.0]$ (or `null`) | VIIRS I-5/M-13 channel temperature (Kelvin, native NaN) |
| **6** | `bright_differential` | `float` | $[-50.0, 200.0]$ (or `null`) | $T_{\text{I4}} - T_{\text{I5}}$ differential (Kelvin) |
| **7** | `confidence_encoded` | `int` | $\{0, 1, 2\}$ | $0=\text{low}, 1=\text{nominal}, 2=\text{high}$ |
| **8** | `daynight_encoded` | `int` | $\{0, 1\}$ | $0=\text{Day pass}, 1=\text{Night pass}$ |
| **9** | `facility_distance_km` | `float` | $\ge 0.0$ | Haversine distance to nearest industrial facility |
| **10** | `is_within_facility` | `int` | $\{0, 1\}$ | Binary facility boundary containment flag |
| **11** | `persistence_7d` | `int` | $\ge 0$ | Detections within 1km over prior 7 days ($t < T$) |
| **12** | `persistence_30d` | `int` | $\ge 0$ | Detections within 1km over prior 30 days ($t < T$) |
| **13** | `night_ratio` | `float` | $[0.0, 1.0]$ | Proportion of nocturnal passes ($t < T$) |
| **14** | `baseline_deviation` | `float` | $\ge 0.0$ | Current FRP / historical facility mean ($t < T$) |
| **15** | `land_cover_code` | `int` | $\ge 0$ | ESA WorldCover 10m land cover class code |

---

## 4. API Endpoints Specification

### 4.1 `GET /api/v1/ml/health`
Returns runtime health, model loading status, library versions, and artifact availability.

**Response Example (HTTP 200)**:
```json
{
  "status": "healthy",
  "binary_model": "loaded",
  "multiclass_model": "loaded",
  "xgboost_version": "3.4.1",
  "shap_version": "0.52.0",
  "feature_count": 15,
  "model_status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
  "artifact_availability": {
    "model_binary.json": true,
    "model_multiclass.json": true
  }
}
```

---

### 4.2 `POST /api/v1/ml/predict/binary`
Runs binary gas flare classification (`GAS_FLARE` vs `NON_FLARE`).

**Request Body**:
```json
{
  "features": {
    "latitude": 21.7082,
    "longitude": 72.5892,
    "frp": 185.0,
    "bright_ti4": 382.4,
    "bright_t31": 318.5,
    "bright_differential": 63.9,
    "confidence_encoded": 2,
    "daynight_encoded": 0,
    "facility_distance_km": 1.04,
    "is_within_facility": 0,
    "persistence_7d": 0,
    "persistence_30d": 0,
    "night_ratio": 0.0,
    "baseline_deviation": 1.0,
    "land_cover_code": 0
  }
}
```

**Response Example (HTTP 200)**:
```json
{
  "model": {
    "name": "xgboost_binary",
    "version": "1.0.0",
    "status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
    "features_count": 15
  },
  "prediction": {
    "predicted_class": "NON_FLARE",
    "probability": 0.7740,
    "probabilities": {
      "NON_FLARE": 0.7740,
      "GAS_FLARE": 0.2260
    }
  },
  "data_mode": "REAL_INFERENCE"
}
```

---

### 4.3 `POST /api/v1/ml/predict/multiclass`
Runs 4-class classification across: `GAS_FLARE`, `MINING`, `WILDFIRE`, `INDUSTRIAL_FIRE`.

**Response Example (HTTP 200)**:
```json
{
  "model": {
    "name": "xgboost_multiclass",
    "version": "1.0.0",
    "status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
    "features_count": 15
  },
  "prediction": {
    "predicted_class": "INDUSTRIAL_FIRE",
    "probability": 0.8324,
    "probabilities": {
      "GAS_FLARE": 0.0512,
      "MINING": 0.0421,
      "WILDFIRE": 0.0743,
      "INDUSTRIAL_FIRE": 0.8324
    }
  },
  "data_mode": "REAL_INFERENCE"
}
```

---

### 4.4 `POST /api/v1/ml/explain`
Generates local TreeSHAP explanations.

**Request Body**:
```json
{
  "model_type": "binary",
  "event_id": "FIRMS_20_4de0a23118a165ebd6e3",
  "features": { ...15 features... }
}
```

**Response Example (HTTP 200)**:
```json
{
  "event_id": "FIRMS_20_4de0a23118a165ebd6e3",
  "model_type": "binary_xgboost",
  "model_version": "1.0.0",
  "predicted_class": "GAS_FLARE",
  "predicted_probability": 0.7123,
  "base_value": 0.02808,
  "margin": 0.90678,
  "additivity_verified": true,
  "feature_values": { ... },
  "top_positive_features": [
    { "feature": "bright_t31", "shap_value": 1.00831, "interpretation": "Pushes classification toward GAS_FLARE" },
    { "feature": "bright_differential", "shap_value": 0.52314, "interpretation": "Pushes classification toward GAS_FLARE" }
  ],
  "top_negative_features": [
    { "feature": "facility_distance_km", "shap_value": -0.85210, "interpretation": "Pushes classification toward NON_FLARE" }
  ],
  "explanation_scope": "XGBoost Classification Contribution (Strictly separate from 0-100 Risk Score)",
  "data_mode": "REAL_INFERENCE"
}
```

---

### 4.5 `POST /api/v1/ml/analyze` (Combined Incident Analysis)
Executes combined intelligence analysis: ML classification + TreeSHAP + deterministic operational risk score + anomaly status.

Supports either passing the `features` vector directly, OR looking up an existing historical observation via `event_id`.

**Response Example (HTTP 200)**:
```json
{
  "event": {
    "event_id": "FIRMS_N_5e488146ec3d1e4a74ca",
    "source": "VIIRS"
  },
  "classification": {
    "model": "xgboost_multiclass",
    "predicted_class": "INDUSTRIAL_FIRE",
    "probability": 0.8324,
    "probabilities": {
      "GAS_FLARE": 0.0512,
      "MINING": 0.0421,
      "WILDFIRE": 0.0743,
      "INDUSTRIAL_FIRE": 0.8324
    }
  },
  "explanation": {
    "method": "TreeSHAP",
    "output_space": "raw_margin",
    "predicted_class": "INDUSTRIAL_FIRE",
    "top_positive_features": [
      { "feature": "frp", "shap_value": 1.16902 },
      { "feature": "bright_t31", "shap_value": 0.43711 }
    ],
    "top_negative_features": [],
    "additivity_verified": true
  },
  "risk": {
    "score": 76,
    "level": "HIGH",
    "method": "deterministic_risk_engine",
    "contributions": [
      {
        "factor": "Thermal Intensity (FRP)",
        "raw_value": "185.0 MW",
        "normalized_value": 1.0,
        "effective_weight": 0.25,
        "points_contribution": 25.0
      },
      {
        "factor": "Facility Proximity",
        "raw_value": "1.04 km",
        "normalized_value": 0.8082,
        "effective_weight": 0.15,
        "points_contribution": 12.12
      }
    ]
  },
  "anomaly": {
    "status": "NORMAL",
    "is_anomaly": false,
    "baseline_deviation": 1.0,
    "method": "historical_baseline"
  },
  "model_status": "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE",
  "data_mode": "REAL_INFERENCE"
}
```

---

## 5. Security & Isolation Safeguards

1. **Fixed Server-Controlled Model Paths**: The API never accepts a model path, file upload, or serialized pickle stream from an HTTP request. Models are loaded strictly from predefined filesystem locations.
2. **No Arbitrary Code Execution**: No `eval()`, `exec()`, or dynamic imports exist in the inference service.
3. **Strict Schema Constraints**: Pydantic forbids extra fields, non-finite floats, out-of-bounds coordinates, and negative distances.
4. **Zero Fallback to Demo Data**: Real inference calls will never silently fall back to demo fixtures. Missing features trigger explicit HTTP 400 validation responses.
