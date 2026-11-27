"""
AgniSense AI — Facilities Endpoints
Provides querying over monitored industrial infrastructure assets.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ....core.database import get_db
from ....models.facility import Facility
from ....schemas.facility import FacilityResponse, FacilityListResponse

router = APIRouter()


@router.get("", response_model=FacilityListResponse, summary="List Monitored Facilities")
def list_facilities(
    db: Optional[Session] = Depends(get_db)
):
    """
    Returns registered industrial facilities monitored for thermal anomalies.
    """
    if db is None:
        return FacilityListResponse(total=0, items=[])

    facilities = db.query(Facility).all()
    return FacilityListResponse(total=len(facilities), items=facilities)


@router.get("/{facility_id}", response_model=FacilityResponse, summary="Get Facility Detail")
def get_facility(
    facility_id: str,
    db: Optional[Session] = Depends(get_db)
):
    """
    Retrieves facility details by ID or external OSM ID.
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database is not available.")

    facility = (
        db.query(Facility)
        .filter((Facility.id == facility_id) | (Facility.source_id == facility_id))
        .first()
    )

    if not facility:
        raise HTTPException(status_code=404, detail=f"Facility '{facility_id}' not found.")

    return facility
