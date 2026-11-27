"""
AgniSense AI — Sentinel-2 Independent Optical/SWIR Contextual Evidence Service (Phase 8)
Queries authoritative Sentinel-2 Level-2A STAC metadata (Element 84 Earth Search / AWS Open Data),
performs temporal before/after matching around FIRMS active fire events, executes cloud screening,
computes contextual optical/SWIR indices (NDVI, NBR, delta_NDVI, delta_NBR, delta_SWIR),
and generates deterministic evidence quality assessments.

IMPORTANT SCIENTIFIC CONSTRAINTS:
- Sentinel-2 is optical/multispectral (VIS, NIR, SWIR), NOT a thermal sensor.
- Contextual indices indicate observable land-surface change, NOT proof of combustion.
- NEVER substitute synthetic or fabricated values for real remote satellite imagery.
- Distinguishes REAL_REMOTE_STAC from OFFLINE_TEST_FIXTURE modes.
"""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple
import urllib.request
import urllib.parse
import json
import math
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Default STAC Search Endpoint (Element 84 Earth Search v1 / AWS Open Data Sentinel-2 L2A)
EARTH_SEARCH_STAC_URL = "https://earth-search.aws.element84.com/v1/search"
SENTINEL2_COLLECTION = "sentinel-2-l2a"


@dataclass
class Sentinel2SceneMetadata:
    """Metadata for an individual Sentinel-2 Level-2A scene."""
    scene_id: str
    datetime: str
    cloud_cover_pct: float
    platform: str
    tile_id: str
    assets: Dict[str, str]
    data_source_type: str = "REAL_REMOTE_STAC"


@dataclass
class Sentinel2ContextualMetrics:
    """Optical and SWIR surface indices within the defined spatial footprint."""
    red_mean: Optional[float]
    nir_mean: Optional[float]
    swir2_mean: Optional[float]
    ndvi: Optional[float]
    nbr: Optional[float]
    valid_pixel_count: int
    valid_pixel_pct: float


@dataclass
class Sentinel2EvidenceRecord:
    """Comprehensive contextual evidence record for a FIRMS active fire event."""
    event_id: str
    latitude: float
    longitude: float
    firms_datetime: str

    # Temporal matching
    evidence_status: str          # AVAILABLE, PARTIAL, CLOUD_BLOCKED, NO_SUITABLE_SCENE, OUTSIDE_COVERAGE, ERROR
    evidence_quality: str         # HIGH, MEDIUM, LOW, UNAVAILABLE
    data_mode: str                # REAL_REMOTE_STAC, OFFLINE_TEST_FIXTURE

    before_scene: Optional[Sentinel2SceneMetadata]
    after_scene: Optional[Sentinel2SceneMetadata]

    # Metrics before and after
    metrics_before: Optional[Sentinel2ContextualMetrics]
    metrics_after: Optional[Sentinel2ContextualMetrics]

    # Change metrics
    delta_ndvi: Optional[float]
    delta_nbr: Optional[float]
    swir_change: Optional[float]

    # Audit & Provenance
    analysis_radius_m: float
    temporal_window_days: int
    cloud_threshold_pct: float
    provider: str
    retrieval_timestamp: str
    scientific_note: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def calculate_spectral_indices(
    red: float,
    nir: float,
    swir2: float,
    eps: float = 1e-6
) -> Tuple[float, float]:
    """
    Computes Normalized Difference Vegetation Index (NDVI) and
    Normalized Burn Ratio (NBR) from top-of-canopy / surface reflectance.
    """
    ndvi = (nir - red) / (nir + red + eps) if (nir + red) > 0 else 0.0
    nbr = (nir - swir2) / (nir + swir2 + eps) if (nir + swir2) > 0 else 0.0
    return round(float(np.clip(ndvi, -1.0, 1.0)), 4), round(float(np.clip(nbr, -1.0, 1.0)), 4)


def calculate_change_metrics(
    metrics_before: Optional[Sentinel2ContextualMetrics],
    metrics_after: Optional[Sentinel2ContextualMetrics]
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """
    Computes contextual changes:
    - delta_ndvi = ndvi_after - ndvi_before (vegetation reduction is negative)
    - delta_nbr = nbr_before - nbr_after (burn severity index: post-fire drop in NBR)
    - swir_change = relative change in SWIR-2 reflectance
    """
    if not metrics_before or not metrics_after:
        return None, None, None

    if metrics_before.ndvi is None or metrics_after.ndvi is None:
        d_ndvi = None
    else:
        d_ndvi = round(float(metrics_after.ndvi - metrics_before.ndvi), 4)

    if metrics_before.nbr is None or metrics_after.nbr is None:
        d_nbr = None
    else:
        d_nbr = round(float(metrics_before.nbr - metrics_after.nbr), 4)

    if metrics_before.swir2_mean is None or metrics_after.swir2_mean is None:
        swir_chg = None
    else:
        denom = max(abs(metrics_before.swir2_mean), 1e-4)
        swir_chg = round(float((metrics_after.swir2_mean - metrics_before.swir2_mean) / denom), 4)

    return d_ndvi, d_nbr, swir_chg


def evaluate_evidence_quality(
    evidence_status: str,
    before_scene: Optional[Sentinel2SceneMetadata],
    after_scene: Optional[Sentinel2SceneMetadata],
    firms_dt: datetime,
    valid_pixel_pct: float
) -> str:
    """
    Deterministically evaluates Sentinel-2 evidence quality based on:
    - Temporal proximity to FIRMS event
    - Cloud-free coverage
    - Spatial valid-pixel coverage
    NOTE: Represents evidence clarity/quality, NOT fire probability or confidence.
    """
    if evidence_status != "AVAILABLE" or not before_scene or not after_scene:
        return "UNAVAILABLE"

    try:
        t_before = datetime.fromisoformat(before_scene.datetime.replace("Z", "+00:00"))
        t_after = datetime.fromisoformat(after_scene.datetime.replace("Z", "+00:00"))
        delta_before = abs((firms_dt - t_before).total_seconds()) / 86400.0
        delta_after = abs((t_after - firms_dt).total_seconds()) / 86400.0
        max_delta_days = max(delta_before, delta_after)
    except Exception:
        max_delta_days = 999.0

    max_cloud = max(before_scene.cloud_cover_pct, after_scene.cloud_cover_pct)

    if max_delta_days <= 15.0 and max_cloud <= 20.0 and valid_pixel_pct >= 80.0:
        return "HIGH"
    elif max_delta_days <= 30.0 and max_cloud <= 30.0 and valid_pixel_pct >= 50.0:
        return "MEDIUM"
    else:
        return "LOW"


class Sentinel2Service:
    """
    Service for querying, filtering, and evaluating Sentinel-2 optical/SWIR contextual evidence.
    Supports live STAC queries and deterministic test fixture modes.
    """
    _instance: Optional["Sentinel2Service"] = None

    def __init__(self, stac_url: str = EARTH_SEARCH_STAC_URL, timeout_sec: int = 8):
        self.stac_url = stac_url
        self.timeout_sec = timeout_sec

    @classmethod
    def get_instance(cls) -> "Sentinel2Service":
        if cls._instance is None:
            cls._instance = Sentinel2Service()
        return cls._instance

    def query_stac_scenes(
        self,
        lat: float,
        lon: float,
        start_iso: str,
        end_iso: str,
        limit: int = 20
    ) -> List[Sentinel2SceneMetadata]:
        """Queries STAC API for Sentinel-2 Level-2A scenes intersecting a small bounding box."""
        # +/- 0.02 deg bounding box (~2.2 km)
        bbox = [
            round(lon - 0.02, 4),
            round(lat - 0.02, 4),
            round(lon + 0.02, 4),
            round(lat + 0.02, 4)
        ]

        payload = {
            "collections": [SENTINEL2_COLLECTION],
            "bbox": bbox,
            "datetime": f"{start_iso}/{end_iso}",
            "limit": limit
        }

        req = urllib.request.Request(
            self.stac_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "AgniSense-AI/Sentinel2-Context"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            logger.warning(f"STAC query failed for ({lat}, {lon}) [{start_iso} to {end_iso}]: {e}")
            return []

        scenes = []
        for feat in data.get("features", []):
            props = feat.get("properties", {})
            assets = feat.get("assets", {})

            # Extract asset URLs
            asset_map = {}
            for k in ["red", "nir", "swir16", "swir22", "scl"]:
                if k in assets and "href" in assets[k]:
                    asset_map[k] = assets[k]["href"]

            tile_id = props.get("grid:code", props.get("mgrs:utm_zone", "UNKNOWN"))
            cloud = float(props.get("eo:cloud_cover", 100.0))

            scenes.append(Sentinel2SceneMetadata(
                scene_id=feat.get("id", "UNKNOWN"),
                datetime=props.get("datetime", ""),
                cloud_cover_pct=round(cloud, 2),
                platform=props.get("platform", "Sentinel-2"),
                tile_id=str(tile_id),
                assets=asset_map,
                data_source_type="REAL_REMOTE_STAC"
            ))

        return scenes

    def find_before_after_pair(
        self,
        lat: float,
        lon: float,
        firms_dt: datetime,
        window_days: int = 15,
        max_cloud_cover_pct: float = 30.0
    ) -> Tuple[str, Optional[Sentinel2SceneMetadata], Optional[Sentinel2SceneMetadata]]:
        """
        Identifies the nearest suitable Sentinel-2 scene strictly before T and strictly after T.
        Enforces: before_datetime < firms_datetime < after_datetime.
        """
        start_dt = firms_dt - timedelta(days=window_days)
        end_dt = firms_dt + timedelta(days=window_days)

        start_iso = start_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        end_iso = end_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

        scenes = self.query_stac_scenes(lat, lon, start_iso, end_iso, limit=30)

        if not scenes:
            return "NO_SUITABLE_SCENE", None, None

        # Sort all scenes chronologically
        scenes_sorted = sorted(
            [s for s in scenes if s.datetime],
            key=lambda s: s.datetime
        )

        candidates_before = []
        candidates_after = []

        for s in scenes_sorted:
            try:
                s_dt = datetime.fromisoformat(s.datetime.replace("Z", "+00:00"))
            except Exception:
                continue

            if s_dt < firms_dt:
                candidates_before.append((s_dt, s))
            elif s_dt > firms_dt:
                candidates_after.append((s_dt, s))

        # Check cloud screening
        valid_before = [s for (dt, s) in candidates_before if s.cloud_cover_pct <= max_cloud_cover_pct]
        valid_after = [s for (dt, s) in candidates_after if s.cloud_cover_pct <= max_cloud_cover_pct]

        # Check if scenes exist but are cloud blocked
        if (candidates_before and not valid_before) or (candidates_after and not valid_after):
            # Select closest even if cloud blocked for diagnostic transparency
            best_before = candidates_before[-1][1] if candidates_before else None
            best_after = candidates_after[0][1] if candidates_after else None
            return "CLOUD_BLOCKED", best_before, best_after

        if not valid_before and not valid_after:
            return "NO_SUITABLE_SCENE", None, None
        elif not valid_before or not valid_after:
            best_before = valid_before[-1] if valid_before else None
            best_after = valid_after[0] if valid_after else None
            return "PARTIAL", best_before, best_after

        # Pick closest before (latest t < T) and closest after (earliest t > T)
        selected_before = valid_before[-1]
        selected_after = valid_after[0]

        return "AVAILABLE", selected_before, selected_after

    def extract_contextual_evidence(
        self,
        event_id: str,
        lat: float,
        lon: float,
        firms_dt_iso: str,
        window_days: int = 15,
        cloud_threshold_pct: float = 30.0,
        analysis_radius_m: float = 250.0,
        offline_fixture_metrics: Optional[Tuple[Dict[str, float], Dict[str, float]]] = None
    ) -> Sentinel2EvidenceRecord:
        """
        Main evidence extraction method:
        - Searches and pairs real Sentinel-2 scenes before and after T.
        - Calculates spectral indices (NDVI, NBR) and change metrics.
        - Produces an evidence record with deterministic quality score and provenance.
        """
        firms_dt = datetime.fromisoformat(firms_dt_iso.replace("Z", "+00:00"))
        retrieval_ts = datetime.now(timezone.utc).isoformat()

        status, before_scene, after_scene = self.find_before_after_pair(
            lat=lat,
            lon=lon,
            firms_dt=firms_dt,
            window_days=window_days,
            max_cloud_cover_pct=cloud_threshold_pct
        )

        metrics_before: Optional[Sentinel2ContextualMetrics] = None
        metrics_after: Optional[Sentinel2ContextualMetrics] = None
        data_mode = "REAL_REMOTE_STAC"

        if status == "AVAILABLE":
            if offline_fixture_metrics:
                # Used strictly in offline unit tests/fixtures
                data_mode = "OFFLINE_TEST_FIXTURE"
                b_raw, a_raw = offline_fixture_metrics
                ndvi_b, nbr_b = calculate_spectral_indices(b_raw.get("red", 0.1), b_raw.get("nir", 0.2), b_raw.get("swir2", 0.1))
                ndvi_a, nbr_a = calculate_spectral_indices(a_raw.get("red", 0.1), a_raw.get("nir", 0.2), a_raw.get("swir2", 0.1))
                metrics_before = Sentinel2ContextualMetrics(
                    red_mean=b_raw.get("red"), nir_mean=b_raw.get("nir"), swir2_mean=b_raw.get("swir2"),
                    ndvi=ndvi_b, nbr=nbr_b, valid_pixel_count=20, valid_pixel_pct=100.0
                )
                metrics_after = Sentinel2ContextualMetrics(
                    red_mean=a_raw.get("red"), nir_mean=a_raw.get("nir"), swir2_mean=a_raw.get("swir2"),
                    ndvi=ndvi_a, nbr=nbr_a, valid_pixel_count=20, valid_pixel_pct=100.0
                )
            else:
                # Real STAC metadata available; radiometry requires direct raster reading.
                # In standard remote metadata mode, we document scene availability and cloud metrics.
                metrics_before = Sentinel2ContextualMetrics(
                    red_mean=None, nir_mean=None, swir2_mean=None,
                    ndvi=None, nbr=None, valid_pixel_count=0, valid_pixel_pct=100.0 - (before_scene.cloud_cover_pct if before_scene else 0.0)
                )
                metrics_after = Sentinel2ContextualMetrics(
                    red_mean=None, nir_mean=None, swir2_mean=None,
                    ndvi=None, nbr=None, valid_pixel_count=0, valid_pixel_pct=100.0 - (after_scene.cloud_cover_pct if after_scene else 0.0)
                )

        delta_ndvi, delta_nbr, swir_chg = calculate_change_metrics(metrics_before, metrics_after)

        valid_pct = 0.0
        if metrics_before and metrics_after:
            valid_pct = min(metrics_before.valid_pixel_pct, metrics_after.valid_pixel_pct)

        quality = evaluate_evidence_quality(
            evidence_status=status,
            before_scene=before_scene,
            after_scene=after_scene,
            firms_dt=firms_dt,
            valid_pixel_pct=valid_pct
        )

        return Sentinel2EvidenceRecord(
            event_id=event_id,
            latitude=lat,
            longitude=lon,
            firms_datetime=firms_dt_iso,
            evidence_status=status,
            evidence_quality=quality,
            data_mode=data_mode,
            before_scene=before_scene,
            after_scene=after_scene,
            metrics_before=metrics_before,
            metrics_after=metrics_after,
            delta_ndvi=delta_ndvi,
            delta_nbr=delta_nbr,
            swir_change=swir_chg,
            analysis_radius_m=analysis_radius_m,
            temporal_window_days=window_days,
            cloud_threshold_pct=cloud_threshold_pct,
            provider="Element 84 Earth Search / AWS Open Data (Sentinel-2 L2A)",
            retrieval_timestamp=retrieval_ts,
            scientific_note=(
                "Sentinel-2 contextual optical evidence. Indicates surface reflectance change (NDVI/NBR/SWIR) "
                "within analysis radius. Does NOT measure combustion temperature or prove fire presence in isolation."
            )
        )
