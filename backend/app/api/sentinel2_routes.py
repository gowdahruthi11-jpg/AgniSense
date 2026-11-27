"""
AgniSense AI — Sentinel-2 Contextual Evidence API Routes (Phase 8)
Standalone contextual endpoints completely separated from ML prediction routes.
"""

from fastapi import APIRouter, Query, HTTPException, status
from typing import Optional, Dict, Any
from datetime import datetime
from app.services.sentinel2 import Sentinel2Service

router = APIRouter(prefix="/context/sentinel2", tags=["Sentinel-2 Optical Context"])


@router.get("/evidence", response_model=Dict[str, Any])
def get_sentinel2_evidence(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Event latitude in WGS84"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Event longitude in WGS84"),
    timestamp: str = Query(..., description="FIRMS event timestamp in ISO format (e.g. 2024-03-14T21:05:00Z)"),
    event_id: Optional[str] = Query(None, description="Optional FIRMS event identifier"),
    window_days: int = Query(15, ge=1, le=60, description="Temporal search window before and after in days"),
    cloud_threshold: float = Query(30.0, ge=0.0, le=100.0, description="Maximum allowable cloud cover percentage"),
    analysis_radius_m: float = Query(250.0, ge=10.0, le=5000.0, description="Analysis buffer radius in meters")
) -> Dict[str, Any]:
    """
    Evaluates observable optical and SWIR land-surface context around a coordinate and timestamp.
    Returns before and after Sentinel-2 scene IDs, cloud metrics, NDVI/NBR indices, and evidence quality.
    """
    try:
        # Validate timestamp format
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid ISO timestamp format. Use YYYY-MM-DDTHH:MM:SSZ."
        )

    service = Sentinel2Service.get_instance()
    record = service.extract_contextual_evidence(
        event_id=event_id or "COORDINATE_QUERY",
        lat=latitude,
        lon=longitude,
        firms_dt_iso=timestamp,
        window_days=window_days,
        cloud_threshold_pct=cloud_threshold,
        analysis_radius_m=analysis_radius_m
    )

    return record.to_dict()
