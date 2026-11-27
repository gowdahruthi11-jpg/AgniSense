# ESA WorldCover 10m Land-Cover Integration

## 1. Executive Summary

Phase 7A integrates authoritative, high-resolution global land-cover context from the **European Space Agency (ESA) WorldCover 10 m 2021 v200** product into the AgniSense AI real thermal event processing pipeline.

This integration empowers downstream operational risk analysts and XGBoost inference models with true 10-meter surface land-cover context for any NASA FIRMS thermal observation, without fabricating numeric defaults or conflating land cover with ground truth.

---

## 2. Dataset Identifier & Technical Specifications

| Parameter | Specification |
| :--- | :--- |
| **Product Name** | ESA WorldCover 10m 2021 v200 |
| **Dataset Version** | `2021_v200` |
| **Provider** | European Space Agency (ESA) / VITO Remote Sensing / AWS Open Data Registry |
| **Data Format** | Cloud Optimized GeoTIFF (COG) with DEFLATE compression and internal overviews |
| **Spatial Resolution** | 10 meters ($0.000083333333333^\circ$ per pixel) |
| **Tile Grid** | $3^\circ \times 3^\circ$ degree global grid tiles |
| **Coordinate System** | EPSG:4326 (WGS84 geographical longitude/latitude) |
| **Authoritative URL** | `https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/` |
| **Open Data Catalog** | [AWS Registry of Open Data — ESA WorldCover](https://registry.opendata.aws/esa-worldcover/) |

---

## 3. Official Categorical Legend & Class Codes

ESA WorldCover uses discrete, categorical unsigned 8-bit integer classes. In accordance with physical data integrity requirements, continuous interpolation is strictly prohibited:

| Class Code | Official Label | Physical Description |
| :---: | :--- | :--- |
| **10** | Tree cover | Canopy cover $>10\%$, tree height $>5\text{ m}$ (forests, plantations) |
| **20** | Shrubland | Woody perennial plants $<5\text{ m}$ tall |
| **30** | Grassland | Natural herbaceous vegetation (prairie, steppe) |
| **40** | Cropland | Cultivated agricultural fields, annual or perennial crops |
| **50** | Built-up | Impervious surfaces, industrial structures, buildings, transport infrastructure |
| **60** | Bare / sparse vegetation | Bare soil, sand, rocks, saline flats, coastal tidal zones ($<10\%$ vegetation) |
| **70** | Snow and ice | Persistent snowpack and glacial ice cover |
| **80** | Permanent water bodies | Lakes, reservoirs, rivers, coastal waters |
| **90** | Herbaceous wetland | Swamps, marshes with waterlogged vegetation |
| **95** | Mangroves | Coastal tidal saline wetland tree canopy |
| **100** | Moss and lichen | Tundra and alpine moss/lichen coverage |

---

## 4. Access Method & Point-to-Pixel Sampling

### 4.1. Tile Grid Calculation
Global tiles are designated by their lower-left (south-west) corner on a 3-degree multiple grid:
$$\text{lat\_floor} = \lfloor \text{latitude} / 3.0 \rfloor \times 3$$
$$\text{lon\_floor} = \lfloor \text{longitude} / 3.0 \rfloor \times 3$$

Example:
- Coordinate: $(21.7082^\circ\text{ N}, 72.5892^\circ\text{ E})$ (Dahej Industrial Corridor)
- $\text{lat\_floor} = 21 \rightarrow \text{N21}$
- $\text{lon\_floor} = 72 \rightarrow \text{E072}$
- Tile Name: `ESA_WorldCover_10m_2021_v200_N21E072_Map.tif`

### 4.2. Streamlined COG HTTP Range Requests
Rather than downloading entire 130+ MB GeoTIFF tiles, `WorldCoverService` leverages `rasterio` and GDAL's virtual file system (`/vsicurl/`) to issue byte-range HTTP requests directly to the AWS Open Data S3 bucket.
- Pixel Sampling: Nearest-neighbor point sampling (`src.sample([(lon, lat)])`).
- Native CRS: Input coordinates are native WGS84 (`EPSG:4326`), eliminating transformation distortion.
- Latency: Cold request $\approx 5\text{–}8\text{ s}$ (fetching TIFF header); in-process cached request $\approx 20\text{ }\mu\text{s}$.

### 4.3. In-Process Spatial Caching
`WorldCoverService` maintains an in-memory LRU cache keyed by:
$$\text{key} = (\text{round}(\text{latitude}, 5), \text{round}(\text{longitude}, 5), \text{version})$$
This eliminates redundant network traffic when analyzing spatially co-located thermal clusters.

---

## 5. Failure Handling & Missing Data Tolerance

Network timeouts, unmapped open ocean coordinates, or unavailable rasters **never** crash FastAPI or fabricate default values.

- If lookup succeeds:
  - `land_cover_code`: Integer class code (e.g., `60`)
  - `lookup_status`: `"AVAILABLE"`
  - `provenance_type`: `"WORLDCOVER"`
  - `available`: `True`
- If lookup fails (HTTP timeout, unmapped ocean, or connection error):
  - `land_cover_code`: `None`
  - `lookup_status`: `"UNAVAILABLE"`
  - `provenance_type`: `"UNAVAILABLE"`
  - `available`: `False`
  - Zero arbitrary fallback substitution: `0`, `50`, or `255` are strictly rejected.
  - XGBoost natively handles missing values via its sparsity-aware branch splitting (`missing=np.nan`).

---

## 6. Scientific Separation: Context vs. Ground Truth

> [!IMPORTANT]
> **ESA WorldCover is Contextual Geospatial Evidence, NOT Fire Ground Truth.**
> 
> 1. **No Fire Verification**: WorldCover describes static surface cover (derived from Sentinel-1 and Sentinel-2 annual composites). It does NOT confirm that an active fire occurred.
> 2. **No Physical Event Classification Proof**: A "Built-up" (Code 50) class does not prove an event is a gas flare or industrial accident. Conversely, an industrial complex situated on reclaimed tidal mudflats may be classified as "Bare / sparse vegetation" (Code 60) by 10 m optical sensors.
> 3. **Non-Equivalence**:
>    $$\text{WorldCover Class} \neq \text{FIRMS Detection} \neq \text{Physical Fire Type} \neq \text{Deterministic Risk Score}$$

---

## 7. WorldCover Training / Inference Provenance Comparison

| Dimension | Training & Evaluation Set (Phases 4A–4B) | Live Inference Pipeline (Phase 7A) |
| :--- | :--- | :--- |
| **Source** | Reference dataset compilation (`dataset_all.csv`) | Live ESA WorldCover 10m 2021 v200 Cloud Optimized GeoTIFFs |
| **Populated Classes** | 0 (Unlinked, 80.6%), 10 (Tree cover, 13.4%), 40 (Cropland, 6.0%) | Actual global 10m categorical classes (10, 20, 30, 40, 50, 60, 80, etc.) |
| **Observation Event (FIRMS_N_5e488146ec3d1e4a74ca)** | `0` (placeholder / unlinked) | `60` ("Bare / sparse vegetation" — coastal tidal mudflat) |
| **Known Distribution Mismatch** | Yes. The training set relied predominantly on unlinked values (0) for industrial events, whereas live inference retrieves genuine ESA WorldCover classes. |
| **Impact on XGBoost** | TreeSHAP attributions accurately reflect feature influence. Native tree split handling accommodates categorical integer features and missing values gracefully. |
| **Scientific Action Taken** | Historical training data and benchmark metrics were **frozen without modification**. Retraining is explicitly prohibited in Phase 7A. |

---

## 8. Real Event Verification Example

### Target Event: `FIRMS_N_5e488146ec3d1e4a74ca`
- **Location**: Dahej Petrochemical Belt, Gujarat ($21.7082^\circ\text{ N}, 72.5892^\circ\text{ E}$)
- **Acquisition**: 2022-10-15 21:30 UTC
- **VIIRS Sensor**: FRP $114.6\text{ MW}$, $T_{I4} = 367.0\text{ K}$, $T_{31} = 305.2\text{ K}$

### WorldCover Extraction Output:
```json
{
  "available": true,
  "class_code": 60,
  "class_label": "Bare / sparse vegetation",
  "dataset_version": "2021_v200",
  "resolution_m": 10,
  "source": "ESA_WORLDCOVER",
  "lookup_status": "AVAILABLE",
  "tile_name": "ESA_WorldCover_10m_2021_v200_N21E072_Map.tif",
  "note": "ESA WorldCover 10m 2021 v200: Bare / sparse vegetation (Code 60)"
}
```

### End-to-End Pipeline Execution:
1. **15-Feature Vector**: Exact canonical order with `land_cover_code = 60`.
2. **XGBoost Inference**: Predicted `INDUSTRIAL_FIRE` (probability 0.5369).
3. **TreeSHAP**: Additivity verified ($|\text{margin} - (\text{base} + \sum \phi_i)| < 10^{-4}$).
4. **Deterministic Physical Risk Score**: $72 / 100$ (High Risk).
5. **Historical Anomaly Engine**: $1.00\times$ (Fallback annotated with `baseline_available: false`).
