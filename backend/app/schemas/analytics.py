"""
AgniSense AI — Analytics API Schemas
"""

from typing import Optional
from pydantic import BaseModel, Field


class AnalyticsSummaryResponse(BaseModel):
    total_events: int = Field(default=0, description="Total active thermal anomaly detections in database")
    facilities_monitored: int = Field(default=0, description="Total industrial facilities registered")
    avg_frp_mw: Optional[float] = Field(default=None, description="Average Fire Radiative Power (MW) across catalog")
    max_frp_mw: Optional[float] = Field(default=None, description="Peak Fire Radiative Power (MW) recorded")
    database_status: str = Field(default="connected", description="Database connection state")
    live_firms_verified: bool = Field(default=False, description="Whether live NASA FIRMS API integration has been verified")
