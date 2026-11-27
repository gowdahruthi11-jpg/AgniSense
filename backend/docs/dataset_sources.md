# AgniSense AI — Dataset Sources & Manifest Documentation (Phase 4A.2)

This document maintains complete provenance records for all data sources ingested into AgniSense AI, ensuring full traceability and legal compliance across multi-year, multi-region archives.

---

## 1. Geographic Regions Selected & Scope Justification

Rather than arbitrarily expanding rows across unrelated terrains, geographic expansion is strictly limited to Indian regions where **both historical science-quality thermal observations and independent reference catalogs exist**:

| Region | Geographic Bounding Box | Key Industrial / Mining Infrastructure | Reference Catalogs Available |
| :--- | :--- | :--- | :--- |
| **Gujarat Industrial Corridor** | `[69.5° E, 20.8° N]` to `[73.5° E, 22.8° N]` | Hazira LNG, Dahej PCPIR, Ankleshwar GIDC, Jamnagar Reliance Refinery | NOAA VNF 3.0, DISHA industrial incident reports, open-cast lignite mines |
| **Maharashtra Industrial Belt** | `[72.8° E, 18.7° N]` to `[73.5° E, 19.4° N]` | Uran ONGC gas terminal, Trombay BPCL/HPCL refineries, Rasayani MIDC chemical zone | NOAA VNF 3.0, Maharashtra DISH regulatory incident logs |
| **Odisha Mining & Steel Corridor** | `[84.8° E, 20.5° N]` to `[86.6° E, 22.2° N]` | Talcher Open-cast Coal Basin (MCL), Angul industrial complex | Maus et al. (2020) Global Mining Data, MCD64A1 burned areas in Similipal |
| **Jharkhand Coal Basin** | `[85.8° E, 23.5° N]` to `[86.8° E, 24.0° N]` | Jharia Coalfield (BCCL), Bokaro steel & coal belt | Maus et al. (2020) Global Mining Data |
| **Chhattisgarh Mining Belt** | `[82.2° E, 22.0° N]` to `[83.2° E, 22.8° N]` | Korba SECL Open Cast Coal Basin | Maus et al. (2020) Global Mining Data |
| **Central Satpura Forest Range** | `[77.8° E, 22.0° N]` to `[78.8° E, 22.8° N]` | Satpura National Park & reserve forest tracts | MODIS MCD64A1 Collection 6.1 Burned Area Product |

---

## 2. Primary Ingestion Sources

### 2.1 NASA FIRMS Active Fire Archive (Multi-Region 2020–2025)
- **Provider**: NASA LANCE / EOSDIS
- **Sensors**: 
  - VIIRS S-NPP (375m active fire product)
  - VIIRS NOAA-20 (375m active fire product)
  - VIIRS NOAA-21 (375m active fire product)
- **Temporal Window**: 2020-06-03 to 2026-02-10 (~5.7 years, 2078 days)
- **License**: NASA Open Data Policy (Public Domain / Free for all uses)
- **Local Storage**: `backend/data/training/raw/firms_india_historical.csv`
- **Checksum**: `sha256:dc44c4f8d8be9cd79f75119199a05b17c598d58a3e4675d1d02df46a3918ce60`
- **Fields Preserved**: `latitude`, `longitude`, `bright_ti4`, `bright_ti5`, `scan`, `track`, `acq_date`, `acq_time`, `satellite`, `instrument`, `confidence`, `frp`, `daynight`, `raw_file_name`, `raw_file_sha256`, `raw_row_idx`.

---

## 3. Independent Reference Catalogs

### 3.1 NOAA VIIRS Nightfire (VNF 3.0) Gas Flare Catalog
- **Provider**: Earth Observation Group (EOG), Payne Institute, Colorado School of Mines / NOAA
- **Citation**: Elvidge, C. D., et al. "Methods for Global Survey of Natural Gas Flaring from VIIRS Data." *Energies* 9.1 (2016): 14.
- **Coverage**: 8 major flare stack clusters across Gujarat (Hazira, Dahej, Jamnagar, Ankleshwar) and Maharashtra (Uran, Trombay, Rasayani).
- **Matching Methodology**:
  - Distance: $\le 0.75\text{ km}$ (VIIRS 375m pixel envelope).
  - Illumination: Strictly night overpasses (`is_night == 1`).
  - Physical: Planck multi-spectral combustion temperature $T \ge 1400\text{ K}$.
  - Result: `label = "GAS_FLARE"`, `label_source = "VNF_REFERENCE"`, `label_type = "REFERENCE_LABEL"`.

### 3.2 Official Industrial Incident Registries (2020–2025)
- **Provider**: Directorate of Industrial Safety and Health (DISH Gujarat & Maharashtra), PESO, State Disaster Management Authorities.
- **Incidents Included**:
  - Dahej Yashashvi Rasayan chemical plant explosion (June 2020)
  - Surat Hazira chemical storage tank fire (Nov 2021)
  - Panoli chemical intermediate runaway reaction (Apr 2022)
  - Rasayani chemical complex multi-reactor fire (Feb 2023)
  - Dahej petrochemical storage tank fire (Oct 2025)
- **Matching Methodology**:
  - Spatial: Proximity $\le 0.50\text{ km}$ of registered asset centroid.
  - Temporal: Incident interval $\pm 12\text{ hours}$.
  - Rule: Facility proximity alone **NEVER** creates an industrial fire label without timestamp coincidence.
  - Result: `label = "INDUSTRIAL_FIRE"`, `label_source = "INDUSTRIAL_INCIDENT_REFERENCE"`, `label_type = "REFERENCE_LABEL"`.

### 3.3 Global Mining Footprint Dataset & OSM Mining Polygons
- **Provider**: Maus et al. (*Nature Scientific Data* 2020) & OSM Mining Contributors.
- **Mines Included**: Tadkeshwar, Rajpardi, Talcher Coalfield, Jharia Coalfield, Korba Coalfield.
- **Matching Methodology**: Containment within active open-cast extraction basin or quarry perimeter.
- **Result**: `label = "MINING"`, `label_source = "GLOBAL_MINING_REFERENCE"`, `label_type = "REFERENCE_LABEL"`.

### 3.4 MODIS MCD64A1 Burned Area Reference Product
- **Provider**: NASA LP DAAC / USGS EROS (Collection 6.1, 500m Monthly Burned Area).
- **Fires Included**: Similipal Reserve Forest Fire (March 2021), Satpura Range Canopy Fire (March 2022), Shoolpaneshwar Forest Fire (Dec 2025).
- **Matching Methodology**: Spatial intersection with mapped burned perimeter within burn date window ($\pm 2\text{ days}$).
- **Rule**: Heuristic "forest + hotspot" is strictly prohibited as ground truth.
- **Result**: `label = "WILDFIRE"`, `label_source = "MCD64A1_REFERENCE"`, `label_type = "REFERENCE_LABEL"`.

---

## 4. Agricultural Burning Status

- **Status**: **`WEAK_LABEL` (Excluded from Evaluation)**
- Observations in cropland during harvest periods without independent farm-level satellite confirmation (e.g., IARI CREAMS bulletin) are classified strictly as `WEAK_LABEL`.
- They are stored in `backend/data/training/processed/dataset_weak_labels.csv` and are **strictly banned from benchmark test sets**.
