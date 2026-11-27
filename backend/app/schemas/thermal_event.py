"""
AgniSense AI — Thermal Event Pydantic Schemas
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ThermalEventBase(BaseModel):
    source: str = Field(..., description="Data source (e.g. VIIRS_NOAA20_NRT)")
    source_event_id: str = Field(..., description="Deterministic external identifier")
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    acq_datetime: datetime = Field(..., description="Acquisition datetime in UTC")
    satellite: str
    instrument: str
    confidence: str
    bright_ti4: float = Field(..., description="I-4 brightness temperature (K)")
    bright_t31: Optional[float] = Field(default=None, description="I-5 brightness temperature (K)")
    frp: float = Field(..., ge=0.0, description="Fire Radiative Power (MW)")
    daynight: str = Field(..., pattern="^[DN]$")


class ThermalEventCreate(ThermalEventBase):
    pass


class ThermalEventResponse(ThermalEventBase):
    id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ThermalEventListResponse(BaseModel):
    total: int
    offset: int
    limit: int
    items: List[ThermalEventResponse]
