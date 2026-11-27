# AgniSense AI — Label Governance, Anti-Leakage & Model Scope Strategy (Phase 4A.2)

## 1. Core Terminology Definitions

| Term | Definition | Primary Evaluation Eligible? |
| :--- | :--- | :--- |
| **OBSERVATION** | An uninterpreted raw satellite detection (e.g. VIIRS 375m active fire record) with measured physical parameters (FRP, brightness temperature, coordinates, acquisition timestamp). | No (Requires label) |
| **DIRECT GROUND TRUTH** | Operational logs or regulatory accident incident reports recorded on-site by plant engineers, first responders, or state safety inspectors with verified coordinates and exact timestamps. | **YES** |
| **REFERENCE LABEL** | An independent, peer-reviewed scientific reference product (e.g. NOAA VNF 3.0 gas flaring catalog, MODIS MCD64A1 burned area perimeter, or Maus et al. global mining footprint) with documented spatial-temporal matching criteria. | **YES** |
| **WEAK LABEL** | Circumstantial, heuristic, or seasonal association (e.g., thermal hotspot falling in cropland during harvest months). Allowed **strictly for exploratory training experiments**. | **NO (Strictly quarantined from test set)** |
| **UNLABELED / BACKGROUND** | Observations with no independent reference match, or background thermal anomalies. Must **never** be silently treated as clean negative examples. | **NO** |
| **CONFLICTED** | Observations matching multiple contradictory reference catalogs (e.g. both a flare stack and an industrial incident). Quarantined with full preserved audit trail. | **NO** |
| **MODEL PREDICTION** | The inferred class and probability distribution output by a trained machine learning algorithm (e.g., XGBoost). Must **never** be back-propagated as training ground truth. | **NO (Prediction target only)** |

---

## 2. Five-Tier Provenance Hierarchy

```
   [DIRECT_GROUND_TRUTH]    (Weight: 1.0)  --> Benchmark Test Set Eligible
             │
   [REFERENCE_LABEL]        (Weight: 0.8)  --> Benchmark Test Set Eligible (if non-conflicted)
             │
   [WEAK_LABEL]             (Weight: 0.3)  --> Exploratory Training ONLY / NEVER in Test Set
             │
   [UNLABELED / CONFLICT]   (Weight: 0.0)  --> Unsupervised / Semi-supervised Pretraining Only
             │
   [DEMO_SYNTHETIC]         (Weight: 0.0)  --> 100% QUARANTINED FROM ALL ML PIPELINES
```

---

## 3. Strict Temporal Lookahead Protection ($t < T$)

A common subtle flaw in geospatial thermal modeling is forward-looking leakage:
- If an event at timestamp $T$ uses a 7-day persistence window that includes detections at $t \ge T$, future fires artificially leak into past events.
- If a facility's baseline deviation includes detections during a post-event explosion, the historical baseline is distorted by the future incident.

**Enforced Guards in `backend/app/ml/features.py`**:
1. `calculate_leak_free_persistence`: Evaluates detections **strictly where $t < T$**. The current observation ($t = T$) and future passes ($t > T$) are excluded.
2. `calculate_leak_free_baseline_deviation`: Computes facility baseline means **strictly from prior detections where $t < T$**.

---

## 4. Negative / Background Sampling Strategy

AgniSense AI rejects naive negative sampling ("everything unlabelled is background"):
- Unlabeled observations in industrial complexes may be unrecorded flare bursts or maintenance venting.
- For binary modeling (`GAS_FLARE` vs `NON_FLARE`), negatives are sampled from **confirmed non-flare reference classes** (e.g. verified mining footprints, verified wildfires, or validated background thermal anomalies far from industrial infrastructure).

---

## 5. Model Scope Recommendation for Phase 4B

Based on empirical class support and reference label independence across the 2020–2025 dataset:

| Model Architecture | Target Classes | Evaluation Feasibility | Recommendation |
| :--- | :--- | :--- | :--- |
| **Option A: 5-Class Multi-Classification** | `GAS_FLARE`, `INDUSTRIAL_FIRE`, `MINING`, `WILDFIRE`, `AGRICULTURAL_BURNING` | **NOT FEASIBLE** | Refused. `AGRICULTURAL_BURNING` has 0 independent evaluation-ready labels. Forcing it would fabricate accuracy. |
| **Option B: 4-Class Multi-Classification** | `GAS_FLARE` (25), `MINING` (15), `WILDFIRE` (9), `INDUSTRIAL_FIRE` (8) | **MARGINALLY FEASIBLE** | Feasible for exploratory experiments with strong tree regularization (`max_depth <= 3`). |
| **Option C: Binary Classification** | `GAS_FLARE` (25) vs `NON_FLARE` (32) | **RECOMMENDED** | Highly balanced, scientifically defensible, clean physical separation (Planck temperature $\ge 1400\text{ K}$). |
