"""
AgniSense AI — Analytics Summary Endpoints
Calculates dynamic aggregations directly from the PostgreSQL database catalog.
"""

from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ....core.config import settings
from ....core.database import get_db, check_db_connection
from ....models.thermal_event import ThermalEvent
from ....models.facility import Facility
from ....schemas.analytics import AnalyticsSummaryResponse

router = APIRouter()


@router.get("/summary", response_model=AnalyticsSummaryResponse, summary="Catalog Analytics Summary")
def get_analytics_summary(
    db: Optional[Session] = Depends(get_db)
):
    """
    Computes real-time catalog metrics from the database.
    Does NOT return fabricated demo figures; returns zeros if catalog is empty.
    """
    db_status = check_db_connection()

    if db is None or not db_status["connected"]:
        return AnalyticsSummaryResponse(
            total_events=0,
            facilities_monitored=0,
            avg_frp_mw=None,
            max_frp_mw=None,
            database_status=db_status["status"],
            live_firms_verified=settings.is_firms_configured()
        )

    # Dynamic query counts and stats
    total_events = db.query(ThermalEvent).count()
    facilities_monitored = db.query(Facility).count()

    avg_frp = None
    max_frp = None

    if total_events > 0:
        avg_frp_val = db.query(func.avg(ThermalEvent.frp)).scalar()
        max_frp_val = db.query(func.max(ThermalEvent.frp)).scalar()
        if avg_frp_val is not None:
            avg_frp = round(float(avg_frp_val), 1)
        if max_frp_val is not None:
            max_frp = round(float(max_frp_val), 1)

    return AnalyticsSummaryResponse(
        total_events=total_events,
        facilities_monitored=facilities_monitored,
        avg_frp_mw=avg_frp,
        max_frp_mw=max_frp,
        database_status="connected",
        live_firms_verified=settings.is_firms_configured()
    )
