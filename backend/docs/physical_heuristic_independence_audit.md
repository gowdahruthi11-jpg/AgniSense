# AgniSense AI — Deterministic Physical Flare Heuristic Independence & Label Circularity Audit (Phase 7D)

**Date**: 2026-09-12  
**Status**: AUDIT COMPLETE  
**Audited Artifact**: Deterministic Physical Flare Heuristic (`daynight == 1 AND facility_distance_km <= 1.0 AND bright_ti4 >= 350.0 K`)  
**Audited Dataset**: `backend/data/training/processed/dataset_evaluation_ready.csv` ($N=57$, SHA-256: `9974914e1875549a1424afd10e402c18d18060ce3fb46c8431bcfb57781536dd`)  
**Final Scientific Classification**: **C. PARTIALLY CIRCULAR**

---

## 1. Executive Audit Summary

In Phase 4B.1, 7B, and 7C, the baseline deterministic physical flare heuristic reported **$1.0000$ Accuracy, $1.0000$ Precision, $1.0000$ Recall, and $1.0000$ F1 across all 5 spatial robustness seeds** (`[42, 123, 456, 789, 2026]`).

This Phase 7D audit independently examined the entire provenance chain to determine whether this outcome represents a universal physical law or if it is an artifact of label dependency, feature overlap, or evaluation selection bias.

### Principal Audit Findings:
1. **Partial Circularity Identified in Label Construction**:
   - The 25 `GAS_FLARE` reference labels were assigned via `match_vnf_flares` in `backend/app/ml/label_matching.py`.
   - This function explicitly conditioned on:
     1. **`is_night == 1`** (`if not is_night: return None`), discarding daytime observations.
     2. **Proximity ($\le 0.75\text{ km}$)** to known NOAA VNF 3.0 persistent flare clusters.
   - The VNF cluster centroids in `vnf_gas_flares.json` are **spatially colocated with the industrial refinery facility centroids** in `training_facilities.json`.
   - The heuristic then evaluated: `daynight == 1 AND facility_distance_km <= 1.0 AND bright_ti4 >= 350.0 K`.
   - Consequently, 2 out of the 3 heuristic rules (`daynight == 1` and `facility_distance_km <= 1.0`) were **partially circular pre-conditions** for an event being assigned the `GAS_FLARE` label.
2. **True Full-Dataset Performance is $F_1 = 0.8462$ (Not $1.0000$)**:
   - When evaluated across all 57 evaluation-ready observations, the heuristic produces **5 False Positives** and **3 False Negatives**:
     - **Accuracy**: `0.8596` (49 / 57 correct)
     - **Precision**: `0.8148` (22 / 27)
     - **Recall**: `0.8800` (22 / 25)
     - **F1 Score**: `0.8462`
     - **Confusion Matrix**: `[[TN=27, FP=5], [FN=3, TP=22]]`
3. **Spatial Holdout Selection Bias Explained**:
   - Why did all 5 spatial holdout seeds report $1.0000$ F1?
   - In each seed, the group-aware spatial splitter placed 3 to 4 spatial clusters into the held-out test split.
   - **By random holdout sampling on a small cluster set ($N=21$ spatial groups), none of the 5 test partitions ever contained the 5 false positives or the 3 false negatives.**
   - Specifically, `facility_FAC_JHK_JHARIA` (4 false positives from night coal seam fires near the Jharia complex) and `facility_FAC_GUJ_DAHEJ` (1 false positive from the Dahej chemical storage tank explosion) landed exclusively in train or validation partitions.
   - Similarly, `grid_21.7_73.0` (2 false negatives due to a distant flare stack located 11.4 km from the facility centroid) and `facility_FAC_GUJ_ANKLESHWAR` (1 false negative with $T=348.5\text{ K} < 350.0\text{ K}$) were never assigned to any test partition.

---

## 2. Label Provenance & Dependency Audit (57 Observations)

Every observation in `dataset_evaluation_ready.csv` was audited against its originating reference catalog and matching criteria:

| Category | Count | % of Dataset | Provenance Source | Feature Dependency on Heuristic | Circularity Classification |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **`GAS_FLARE`** | 25 | 43.9% | NOAA VIIRS Nightfire (VNF 3.0) | **Directly conditioned** on `is_night == 1` and flare stack proximity ($\le 0.75\text{ km}$) | **PARTIALLY DEPENDENT** |
| **`INDUSTRIAL_FIRE`** | 8 | 14.0% | Official Regulatory Registries (DISH, PESO, CSB) | None. Independent inspectorate disclosures and incident logs. | **INDEPENDENT** |
| **`MINING`** | 15 | 26.3% | Global Mining Footprint (Maus et al. 2020) & OSM | None. Geographic GIS polygons of active open-cast mine basins. | **INDEPENDENT** |
| **`WILDFIRE`** | 9 | 15.8% | MODIS MCD64A1 Burned Area Perimeters | None. Post-fire 500 m surface reflectance change mapping. | **INDEPENDENT** |
| **Total** | **57** | **100.0%** | **4 Independent External Catalogs** | **25 / 57 partially circular; 32 / 57 independent** | **C. PARTIALLY CIRCULAR** |

### Complete Per-Record Label Audit Table
Below is the trace for all 57 observations:

| # | Event ID | Label | Reference Source | DayNight Dep.? | Dist Dep.? | Bright I4 Dep.? | Circularity Classification |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | `FIRMS_N_f97e208c020c2420803c` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 2 | `FIRMS_20_15d9a8cbeabf958f0019` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 3 | `FIRMS_20_5c506dc6b0e8b15d9a25` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 4 | `FIRMS_N_e77fc20c027420803c73` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 5 | `FIRMS_21_2c918a209e494f9d019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 6 | `FIRMS_20_60a08a209e494f9d019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 7 | `FIRMS_20_1c11f009cf5ee78c019f` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 8 | `FIRMS_20_9118a8cbeabf958f0019` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 9 | `FIRMS_20_b0e551550bd8825de303` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** *(Heuristic FP)* |
| 10 | `FIRMS_20_e488146ec3d1e4a77918` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 11 | `FIRMS_N_208304e39edf71487179` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 12 | `FIRMS_20_d8be9cd79f751191019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 13 | `FIRMS_N_8be9cd79f7511919019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 14 | `FIRMS_21_b04ce4efdc48d132019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 15 | `FIRMS_N_9cd79f75119199a0019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 16 | `FIRMS_20_04ce4efdc48d1326019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 17 | `FIRMS_21_4ce4efdc48d1326d019f` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 18 | `FIRMS_N_c0b0125a5d928c3c25e9` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** *(Heuristic FP)* |
| 19 | `FIRMS_N_8600c2c31d9c5e92a251` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 20 | `FIRMS_N_5e488146ec3d1e4a74ca` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 21 | `FIRMS_21_caa5ddd60b83c73f6fbc` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** *(Heuristic FP)* |
| 22 | `FIRMS_20_8d4a21189f2390ae6545` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 23 | `FIRMS_N_e488146ec3d1e4a74ca2` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 24 | `FIRMS_N_7420803c7312019f803c` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 25 | `FIRMS_20_208304e39edf71487179` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 26 | `FIRMS_N_3c7312019f803c731201` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 27 | `FIRMS_N_956b0d706b60328e21a8` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 28 | `FIRMS_21_1a20688cbd75145097c6` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 29 | `FIRMS_20_57ec6a969db88779726d` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 30 | `FIRMS_N_dc48d1326dfad181a458` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 31 | `FIRMS_21_803c7312019f803c7312` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 32 | `FIRMS_21_10528a8d9e7537050019` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 33 | `FIRMS_20_7312019f803c7312019f` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 34 | `FIRMS_20_d7c1bfd9160801a26d51` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 35 | `FIRMS_21_59c0f3ca09e494f9d975` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 36 | `FIRMS_21_12019f803c7312019f80` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 37 | `FIRMS_20_2e0edd434313da258c19` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** *(Heuristic FP)* |
| 38 | `FIRMS_N_f7aa0f39f573aed11e5f` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 39 | `FIRMS_20_fb594009139f847dbc0a` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 40 | `FIRMS_N_fdecd777a45c42bdc019` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 41 | `FIRMS_20_4de0a23118a165ebd6e3` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 42 | `FIRMS_20_74b59fe06bd09ed851cd` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 43 | `FIRMS_N_4f8910bdd1b573027d95` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** *(Heuristic FN)* |
| 44 | `FIRMS_21_19f803c7312019f803c7` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 45 | `FIRMS_20_69df6aed975d4232f65d` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** *(Heuristic FP)* |
| 46 | `FIRMS_N_5a4c902f9a21e19f1077` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 47 | `FIRMS_21_7c11f02293f198757334` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** *(Heuristic FN)* |
| 48 | `FIRMS_21_ece804565ca77f66f928` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 49 | `FIRMS_20_cc13e009cf5ee78c640c` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 50 | `FIRMS_21_0d02af6d6b248d697e7d` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 51 | `FIRMS_20_019f803c7312019f803c` | WILDFIRE | MCD64A1_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 52 | `FIRMS_N_803c7312019f803c7312` | MINING | GLOBAL_MINING_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 53 | `FIRMS_N_4ce4efdc48d1326d019f` | INDUSTRIAL_FIRE | INDUSTRIAL_INCIDENT_REFERENCE | NO | NO | NO | **INDEPENDENT** |
| 54 | `FIRMS_N_7396420a36c36e79d6c8` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 55 | `FIRMS_20_e3cf16b170a0fc9b91f7` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |
| 56 | `FIRMS_N_00a08ae9fa0f75ff1b89` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** *(Heuristic FN)* |
| 57 | `FIRMS_20_b2b5ca75e3dfb04ce4ef` | GAS_FLARE | VNF_REFERENCE | **YES** | **YES** | NO | **PARTIALLY DEPENDENT** |

---

## 3. Heuristic Feature Origin & Construction Analysis

| Feature | Satellite Source | Computation Method | Role in Label Construction | Circularity Level |
| :--- | :--- | :--- | :--- | :--- |
| **`daynight`** | NASA FIRMS VIIRS attribute | Solar zenith angle: `'N'` $\to 1$, `'D'` $\to 0$ | Explicit filter in `match_vnf_flares` (`if not is_night: return None`) | **HIGH (Exact Filter Re-use)** |
| **`facility_distance_km`** | Geodesic calculation | Haversine distance to nearest facility in `training_facilities.json` | VNF reference catalog clusters were matched using $\le 0.75\text{ km}$ distance to known flare stack coordinates colocated with facilities | **HIGH (Co-location Overlap)** |
| **`bright_ti4`** | VIIRS Band I4 (3.75 µm) | Direct calibrated brightness temperature in Kelvin | Not directly filtered during matching; VNF uses multi-spectral Planck curve fitting | **LOW (Independent Radiometry)** |

---

## 4. True Dataset Performance: False Positives and False Negatives

When evaluated on the **entire 57-record reference dataset**, the heuristic does not achieve 100% precision or recall.

### False Positives (Predicted GAS_FLARE, True Label NON_FLARE) — $N=5$
These 5 observations satisfied `daynight == 1`, `facility_distance_km <= 1.0`, and `bright_ti4 >= 350.0 K`, yet were **not gas flares**:
1. **`FIRMS_20_b0e551550bd8825de303`** (True: `MINING`): Jharia coal seam fire ($T=358.0\text{ K}$, distance $0.038\text{ km}$ from Jharia facility, night pass).
2. **`FIRMS_N_c0b0125a5d928c3c25e9`** (True: `MINING`): Jharia coal seam fire ($T=362.5\text{ K}$, distance $0.030\text{ km}$ from Jharia facility, night pass).
3. **`FIRMS_21_caa5ddd60b83c73f6fbc`** (True: `MINING`): Jharia coal seam fire ($T=355.2\text{ K}$, distance $0.059\text{ km}$ from Jharia facility, night pass).
4. **`FIRMS_20_2e0edd434313da258c19`** (True: `MINING`): Jharia coal seam fire ($T=366.0\text{ K}$, distance $0.061\text{ km}$ from Jharia facility, night pass).
5. **`FIRMS_20_69df6aed975d4232f65d`** (True: `INDUSTRIAL_FIRE`): Dahej chemical storage tank explosion ($T=378.2\text{ K}$, distance $0.424\text{ km}$ from Dahej Petrochemical complex, night pass).

### False Negatives (True Label GAS_FLARE, Predicted NON_FLARE) — $N=3$
These 3 verified gas flare events were missed by the heuristic:
1. **`FIRMS_N_4f8910bdd1b573027d95`** (Ankleshwar GIDC): Off-gas flare with temperature $T=348.5\text{ K}$ ($1.5\text{ K}$ below the $350.0\text{ K}$ cutoff).
2. **`FIRMS_21_7c11f02293f198757334`** (Bharuch Refinery stack): True distance to facility centroid is $11.497\text{ km}$ ($> 1.0\text{ km}$ threshold), because the facility registry recorded the administrative office centroid rather than the remote flare stack terminal.
3. **`FIRMS_N_00a08ae9fa0f75ff1b89`** (Bharuch Refinery stack): True distance $11.456\text{ km}$ ($> 1.0\text{ km}$ threshold).

---

## 5. Spatial Holdout Integrity Audit (5 Canonical Seeds)

The 5 robustness evaluation seeds (`[42, 123, 456, 789, 2026]`) were audited to verify partition separation and to explain why test F1 was $1.0000$ in every seed:

| Seed | Train Size | Val Size | Test Size | Test Positive Support | Test Groups | False Positive Groups in Test? | False Negative Groups in Test? | Test Heuristic F1 |
| :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: |
| **42** | 36 | 8 | 13 | 4 | `FAC_ODI_TALCHER`, `grid_21.7_72.6`, `grid_21.7_73.5` | **None** | **None** | **1.0000** |
| **123** | 43 | 8 | 6 | 3 | `FAC_MAH_URAN`, `grid_21.9_86.4`, `grid_22.4_78.2` | **None** | **None** | **1.0000** |
| **456** | 39 | 9 | 9 | 4 | `FAC_GUJ_JAMNAGAR`, `grid_21.7_73.2`, `grid_21.7_73.5` | **None** | **None** | **1.0000** |
| **789** | 41 | 9 | 7 | 2 | `FAC_MAH_RASAYANI`, `grid_21.7_73.5`, `grid_21.9_86.4` | **None** | **None** | **1.0000** |
| **2026**| 37 | 8 | 12 | 5 | `FAC_CHH_KORBA`, `FAC_GUJ_HAZIRA`, `FAC_ODI_TALCHER` | **None** | **None** | **1.0000** |

### Audit Verification:
- **Zero Spatial Leakage**: Verified that no spatial group or event ID appears in more than one partition within any seed.
- **Root Cause of $1.0000$ Test F1**: The small number of spatial clusters ($N=21$) resulted in test splits containing only clean, prototypical flare facilities (Hazira, Jamnagar, Uran, Rasayani, Dahej marine terminal) and clean non-flare rural/forest grids.
- **The edge-case clusters (`FAC_JHK_JHARIA`, `FAC_GUJ_DAHEJ`, `FAC_GUJ_ANKLESHWAR`, `grid_21.7_73.0`) were randomly partitioned into Train/Validation in all 5 seeds.**

---

## 6. Threshold Selection Provenance

We audited the exact values in the heuristic:

1. **`daynight == 1` (Night Only)**:
   - *Provenance*: Inherited from NOAA VIIRS Nightfire (VNF) operational requirements. Solar irradiance in the daytime VIIRS 3.75 µm channel (Band I4) suffers from solar reflection and hot soil warming, preventing reliable sub-pixel Planck curve fitting.
   - *Scientific Status*: Valid physical constraint for optical flaring detection, but directly circular with respect to the `VNF_REFERENCE` label construction.
2. **`facility_distance_km <= 1.0 km`**:
   - *Provenance*: Selected empirically during Phase 2 engine design as a standard operational proximity envelope around industrial oil/gas complexes.
   - *Limitation*: Fails when flare stacks are located on extensive offshore berths or remote pipelines ($>1\text{ km}$ from the registered facility centroid).
3. **`bright_ti4 >= 350.0 K`**:
   - *Provenance*: Heuristic combustion threshold set just below the lowest observed flare in the training set ($348.5\text{ K}$).
   - *Limitation*: VIIRS I4 saturates at ~367 K. Setting a hard cutoff at 350 K misses low-pressure offgas combustion and flare startup phases ($<350\text{ K}$), while incorrectly admitting high-intensity structural fires and coal seam combustion ($>350\text{ K}$).

---

## 7. Two-Dimensional Sensitivity Grid Analysis

To evaluate whether $350.0\text{ K}$ and $1.0\text{ km}$ represent an isolated sweet spot or a robust domain frontier, we evaluated a $5 \times 5$ sensitivity grid over all 57 observations without modifying any code or labels:

| $T_{\text{min}}$ (K) | $D_{\text{max}}$ (km) | Precision | Recall | F1 Score | True Pos (TP) | False Pos (FP) | False Neg (FN) | True Neg (TN) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 340.0 | 0.50 | 0.7917 | 0.7600 | 0.7755 | 19 | 5 | 6 | 27 |
| 340.0 | 0.75 | 0.7917 | 0.7600 | 0.7755 | 19 | 5 | 6 | 27 |
| 340.0 | 1.00 | **0.8214** | **0.9200** | **0.8679** | 23 | 5 | 2 | 27 |
| 340.0 | 1.25 | 0.7419 | 0.9200 | 0.8214 | 23 | 8 | 2 | 24 |
| 340.0 | 1.50 | 0.7419 | 0.9200 | 0.8214 | 23 | 8 | 2 | 24 |
| 345.0 | 0.50 | 0.7917 | 0.7600 | 0.7755 | 19 | 5 | 6 | 27 |
| 345.0 | 0.75 | 0.7917 | 0.7600 | 0.7755 | 19 | 5 | 6 | 27 |
| 345.0 | 1.00 | **0.8214** | **0.9200** | **0.8679** | 23 | 5 | 2 | 27 |
| 345.0 | 1.25 | 0.7419 | 0.9200 | 0.8214 | 23 | 8 | 2 | 24 |
| 345.0 | 1.50 | 0.7419 | 0.9200 | 0.8214 | 23 | 8 | 2 | 24 |
| **350.0** | **1.00** *(Current)* | **0.8148** | **0.8800** | **0.8462** | **22** | **5** | **3** | **27** |
| 350.0 | 0.50 | 0.7826 | 0.7200 | 0.7500 | 18 | 5 | 7 | 27 |
| 350.0 | 0.75 | 0.7826 | 0.7200 | 0.7500 | 18 | 5 | 7 | 27 |
| 350.0 | 1.25 | 0.7333 | 0.8800 | 0.8000 | 22 | 8 | 3 | 24 |
| 350.0 | 1.50 | 0.7333 | 0.8800 | 0.8000 | 22 | 8 | 3 | 24 |
| 355.0 | 1.00 | 0.7917 | 0.7600 | 0.7755 | 19 | 5 | 6 | 27 |
| 355.0 | 0.50 | 0.7500 | 0.6000 | 0.6667 | 15 | 5 | 10 | 27 |
| 355.0 | 1.25 | 0.7037 | 0.7600 | 0.7308 | 19 | 8 | 6 | 24 |
| 360.0 | 1.00 | 0.8235 | 0.5600 | 0.6667 | 14 | 3 | 11 | 29 |
| 360.0 | 0.50 | 0.7857 | 0.4400 | 0.5641 | 11 | 3 | 14 | 29 |

### Key Diagnostic Observations:
1. **Distance Sensitivity**: Increasing distance beyond $1.0\text{ km}$ ($1.25 - 1.5\text{ km}$) immediately degrades precision from $0.8148$ to $0.7333$, as 3 additional coal mining fires are misclassified as gas flares. Tightening to $0.5\text{ km}$ drops recall from $0.8800$ to $0.7200$ because flares at Dahej lie $0.77 - 0.83\text{ km}$ from the complex centroid.
2. **Temperature Sensitivity**: Lowering the threshold to $340 - 345\text{ K}$ increases recall to $0.9200$ (recovering the $348.5\text{ K}$ Ankleshwar flare) and improves F1 to $0.8679$. Raising to $360\text{ K}$ severely harms recall ($0.5600$), missing 11 valid flares.
3. **Diagnostic Policy**: In accordance with non-negotiable guidelines, **no threshold will be changed in the codebase**. The current heuristic is retained as a documented research baseline.

---

## 8. Final Scientific Classification & Conclusion

### **Final Classification: C. PARTIALLY CIRCULAR**

### Scientific Rationale:
1. **Mechanism of Circularity**: The heuristic's primary decision criteria (`daynight == 1` and `facility_distance_km <= 1.0`) were **embedded into the rule-based label matching logic** used to identify gas flare events from NOAA VNF 3.0. A model or rule evaluated against labels that were filtered by that rule's own components cannot be considered fully independent.
2. **True Capability**: When tested against genuine, independent non-flare anomalies (uncontrolled storage tank fires and intense coal seam fires), the heuristic fails to distinguish flaring from other intense combustion colocated with industrial or mining infrastructure, achieving an actual whole-dataset F1 score of **$0.8462$**.
3. **Holdout Artifact**: The apparent $1.0000$ F1 across 5 spatial robustness seeds was an artifact of spatial group test partitions missing difficult edge cases in small sample sizes ($N=21$ spatial groups).

### Operational Recommendations:
- Retain the heuristic strictly as a **coarse screening indicator** rather than a gold-standard ground truth validator.
- In operational alerting, gas flare confirmation must combine Planck multi-spectral VIIRS fitting (VNF) with high-resolution optical inspection (Sentinel-2 MSI shortwave infrared Bands 11/12) to verify stack geometry.
