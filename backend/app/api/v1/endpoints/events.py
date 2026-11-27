"""
AgniSense AI — Thermal Events Endpoints
Provides querying and filtering over ingested NASA FIRMS active thermal anomalies.
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ....core.database import get_db
from ....models.thermal_event import ThermalEvent
from ....schemas.thermal_event import ThermalEventResponse, ThermalEventListResponse

router = APIRouter()


@router.get("", response_model=ThermalEventListResponse, summary="Query Ingested Thermal Events")
def list_thermal_events(
    limit: int = Query(default=50, ge=1, le=500, description="Max records to return"),
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    start: Optional[datetime] = Query(default=None, description="Start acquisition UTC timestamp"),
    end: Optional[datetime] = Query(default=None, description="End acquisition UTC timestamp"),
    source: Optional[str] = Query(default=None, description="Filter by sensor feed (e.g. VIIRS_NOAA20_NRT)"),
    bbox: Optional[str] = Query(default=None, description="Bounding box: minLon,minLat,maxLon,maxLat"),
    risk_level: Optional[str] = Query(default=None, description="Reserved for server-side risk filtering (Phase 4)"),
    db: Optional[Session] = Depends(get_db)
):
    """
    Retrieves active thermal anomaly detections ingested from NASA FIRMS.
    Returns real PostgreSQL/PostGIS database records when available.
    """
    if db is None:
        return ThermalEventListResponse(
            total=0,
            offset=offset,
            limit=limit,
            items=[]
        )

    query = db.query(ThermalEvent)

    if source:
        query = query.filter(ThermalEvent.source == source)

    if start:
        query = query.filter(ThermalEvent.acq_datetime >= start)

    if end:
        query = query.filter(ThermalEvent.acq_datetime <= end)

    if bbox:
        try:
            parts = [float(p.strip()) for p in bbox.split(",")]
            if len(parts) == 4:
                min_lon, min_lat, max_lon, max_lat = parts
                query = query.filter(
                    ThermalEvent.longitude >= min_lon,
                    ThermalEvent.longitude <= max_lon,
                    ThermalEvent.latitude >= min_lat,
                    ThermalEvent.latitude <= max_lat
                )
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid bbox format. Expected 'minLon,minLat,maxLon,maxLat'")

    total = query.count()
    items = query.order_by(desc(ThermalEvent.acq_datetime)).offset(offset).limit(limit).all()

    return ThermalEventListResponse(
        total=total,
        offset=offset,
        limit=limit,
        items=items
    )


@router.get("/{event_id}", response_model=ThermalEventResponse, summary="Get Thermal Event Detail")
def get_thermal_event(
    event_id: str,
    db: Optional[Session] = Depends(get_db)
):
    """
    Retrieves a single thermal event detection by its internal ID or source_event_id.
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database is not available.")

    event = (
        db.query(ThermalEvent)
        .filter(
            (ThermalEvent.id == event_id) | (ThermalEvent.source_event_id == event_id)
        )
        .first()
    )

    if not event:
        raise HTTPException(status_code=404, detail=f"Thermal event '{event_id}' not found.")

    return event
