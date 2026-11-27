"""
AgniSense AI — ESA WorldCover 10m Land-Cover Integration Service (Phase 7A)
Provides authoritative point-to-pixel categorical land-cover extraction from
the official ESA WorldCover 10m (2021 v200) Cloud Optimized GeoTIFF (COG) dataset.

CRITICAL SCIENTIFIC PRINCIPLES:
1. ESA WorldCover describes surface vegetation/built-up status at the event location.
2. It does NOT independently prove fire occurrence, FIRMS detection validity,
   or physical fire classification.
3. Categorical integer class codes are strictly preserved. Continuous interpolation
   or fabricated numeric fallbacks (e.g. 0, 50) are forbidden.
4. When unintegrated, off-grid, or network-interrupted, cleanly returns None with
   lookup_status='UNAVAILABLE'.
"""

import os
import math
import logging
from typing import Optional, Dict, Any, Tuple
from functools import lru_cache

logger = logging.getLogger(__name__)

# Official ESA WorldCover 2021 v200 Legend (Categorical integer encoding)
ESA_WORLDCOVER_CLASSES: Dict[int, str] = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}

# Product Metadata
WORLDCOVER_METADATA = {
    "product_name": "ESA WorldCover 10m 2021 v200",
    "dataset_version": "2021_v200",
    "resolution_m": 10,
    "crs": "EPSG:4326",
    "source": "ESA_WORLDCOVER",
    "provider": "European Space Agency / VITO / AWS Open Data",
    "grid_size_deg": 3,
    "tile_url_base": "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/",
}


def validate_wgs84_coordinates(latitude: float, longitude: float) -> None:
    """
    Validates that latitude and longitude are finite floats within standard WGS84 bounds.
    Rejects NaN, Inf, and out-of-range values.
    """
    if math.isnan(latitude) or math.isinf(latitude):
        raise ValueError(f"Invalid latitude '{latitude}': must be a finite float.")
    if math.isnan(longitude) or math.isinf(longitude):
        raise ValueError(f"Invalid longitude '{longitude}': must be a finite float.")
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError(f"Latitude {latitude} out of bounds: must be within [-90, +90].")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError(f"Longitude {longitude} out of bounds: must be within [-180, +180].")


def compute_worldcover_tile_name(
    latitude: float,
    longitude: float,
    year: int = 2021,
    version: str = "v200"
) -> str:
    """
    Computes the standard ESA WorldCover 3x3 degree tile filename covering the coordinates.
    Tiles are aligned to 3-degree grid multiples. Filename coordinate denotes the bottom-left corner.
    Example: (21.7082, 72.5892) -> ESA_WorldCover_10m_2021_v200_N21E072_Map.tif
    """
    validate_wgs84_coordinates(latitude, longitude)

    lat_floor = int(math.floor(latitude / 3.0) * 3)
    lon_floor = int(math.floor(longitude / 3.0) * 3)

    lat_prefix = "N" if lat_floor >= 0 else "S"
    lon_prefix = "E" if lon_floor >= 0 else "W"

    lat_str = f"{lat_prefix}{abs(lat_floor):02d}"
    lon_str = f"{lon_prefix}{abs(lon_floor):03d}"

    return f"ESA_WorldCover_10m_{year}_{version}_{lat_str}{lon_str}_Map.tif"


class WorldCoverService:
    """
    Service for querying ESA WorldCover 10m land cover rasters.
    Uses rasterio for deterministic point-to-pixel sampling over Cloud Optimized GeoTIFFs (COGs).
    Includes in-process caching and graceful error fallback.
    """

    def __init__(
        self,
        tile_base_url: Optional[str] = None,
        timeout_seconds: int = 5,
        cache_maxsize: int = 1024
    ):
        self.tile_base_url = tile_base_url or WORLDCOVER_METADATA["tile_url_base"]
        self.timeout_seconds = timeout_seconds
        self._cache: Dict[Tuple[float, float, str], Dict[str, Any]] = {}
        self._cache_maxsize = cache_maxsize

    def lookup(
        self,
        latitude: float,
        longitude: float,
        raster_path_override: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extracts categorical ESA WorldCover class for a coordinate pair (WGS84 EPSG:4326).

        Returns:
            Dict with keys:
                - land_cover_code: Optional[int] (e.g. 60)
                - land_cover_label: Optional[str] (e.g. "Bare / sparse vegetation")
                - source: "ESA_WORLDCOVER"
                - dataset_version: "2021_v200"
                - resolution_m: 10
                - lookup_status: "AVAILABLE" | "UNAVAILABLE"
                - tile_name: str
                - note: str
        """
        validate_wgs84_coordinates(latitude, longitude)

        # 5-decimal precision (~1.1 meter resolution) for spatial cache key
        cache_key = (round(latitude, 5), round(longitude, 5), raster_path_override or "DEFAULT")
        if cache_key in self._cache:
            return self._cache[cache_key]

        tile_name = compute_worldcover_tile_name(latitude, longitude)
        raster_source = raster_path_override or f"{self.tile_base_url}{tile_name}"

        # Lazy import rasterio inside method to allow graceful fallback if not installed
        try:
            import rasterio
            from rasterio.errors import RasterioIOError
        except ImportError:
            logger.warning("rasterio is not installed. WorldCover lookup unavailable.")
            res = {
                "land_cover_code": None,
                "land_cover_label": None,
                "source": WORLDCOVER_METADATA["source"],
                "dataset_version": WORLDCOVER_METADATA["dataset_version"],
                "resolution_m": WORLDCOVER_METADATA["resolution_m"],
                "lookup_status": "UNAVAILABLE",
                "tile_name": tile_name,
                "note": "WorldCover rasterio library not installed; native NaN will be used."
            }
            return res

        try:
            # Set GDAL timeouts so remote COG range requests do not block the thread indefinitely
            env_options = {
                "GDAL_HTTP_TIMEOUT": str(self.timeout_seconds),
                "CPL_VSIL_CURL_TIMEOUT": str(self.timeout_seconds),
                "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
            }

            with rasterio.Env(**env_options):
                with rasterio.open(raster_source) as src:
                    # Query coordinate (lon, lat) in WGS84 EPSG:4326
                    coords = [(longitude, latitude)]
                    sample_gen = src.sample(coords, indexes=1)
                    raw_val = next(sample_gen)[0]
                    int_val = int(raw_val)

            # Check if extracted value corresponds to a valid ESA WorldCover class
            if int_val in ESA_WORLDCOVER_CLASSES:
                label = ESA_WORLDCOVER_CLASSES[int_val]
                result = {
                    "land_cover_code": int_val,
                    "land_cover_label": label,
                    "source": WORLDCOVER_METADATA["source"],
                    "dataset_version": WORLDCOVER_METADATA["dataset_version"],
                    "resolution_m": WORLDCOVER_METADATA["resolution_m"],
                    "lookup_status": "AVAILABLE",
                    "tile_name": tile_name,
                    "note": f"ESA WorldCover 10m 2021 v200: {label} (Code {int_val})"
                }
            elif int_val == 0 or int_val == 255:
                # 0 or 255 is often nodata/ocean in satellite tiles
                result = {
                    "land_cover_code": None,
                    "land_cover_label": None,
                    "source": WORLDCOVER_METADATA["source"],
                    "dataset_version": WORLDCOVER_METADATA["dataset_version"],
                    "resolution_m": WORLDCOVER_METADATA["resolution_m"],
                    "lookup_status": "UNAVAILABLE",
                    "tile_name": tile_name,
                    "note": f"Observation point lies on NoData or unclassified pixel (raw={int_val})."
                }
            else:
                result = {
                    "land_cover_code": int_val,
                    "land_cover_label": f"Class {int_val}",
                    "source": WORLDCOVER_METADATA["source"],
                    "dataset_version": WORLDCOVER_METADATA["dataset_version"],
                    "resolution_m": WORLDCOVER_METADATA["resolution_m"],
                    "lookup_status": "AVAILABLE",
                    "tile_name": tile_name,
                    "note": f"ESA WorldCover 10m 2021 v200: Class {int_val}"
                }

        except Exception as exc:
            logger.warning(f"WorldCover lookup failed for ({latitude}, {longitude}) from {raster_source}: {exc}")
            result = {
                "land_cover_code": None,
                "land_cover_label": None,
                "source": WORLDCOVER_METADATA["source"],
                "dataset_version": WORLDCOVER_METADATA["dataset_version"],
                "resolution_m": WORLDCOVER_METADATA["resolution_m"],
                "lookup_status": "UNAVAILABLE",
                "tile_name": tile_name,
                "note": f"WorldCover lookup unavailable ({type(exc).__name__}): native NaN will be used."
            }

        # Save to local cache
        if len(self._cache) >= self._cache_maxsize:
            # Simple eviction of oldest item
            self._cache.pop(next(iter(self._cache)))
        self._cache[cache_key] = result

        return result


# Module-level singleton
_worldcover_service_instance: Optional[WorldCoverService] = None


def get_worldcover_service() -> WorldCoverService:
    """Returns the singleton instance of WorldCoverService."""
    global _worldcover_service_instance
    if _worldcover_service_instance is None:
        _worldcover_service_instance = WorldCoverService()
    return _worldcover_service_instance
