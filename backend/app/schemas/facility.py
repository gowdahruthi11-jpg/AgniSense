"""
AgniSense AI — Facility Pydantic Schemas
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class FacilityBase(BaseModel):
    id: str
    name: str
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    source: str = "OSM"
    source_id: Optional[str] = None


class FacilityResponse(FacilityBase):
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FacilityListResponse(BaseModel):
    total: int
    items: List[FacilityResponse]
