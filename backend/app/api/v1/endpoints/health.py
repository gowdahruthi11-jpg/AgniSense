"""
AgniSense AI — Health Check Endpoint
"""

from fastapi import APIRouter
from ....core.config import settings
from ....core.database import check_db_connection

router = APIRouter()


@router.get("/health", summary="System Health Check")
def health_check():
    """
    Returns the operational status of the AgniSense AI API service,
    database connectivity, and NASA FIRMS configuration state.
    """
    db_status = check_db_connection()
    firms_configured = settings.is_firms_configured()

    return {
        "status": "ok",
        "service": "agnisense-api",
        "environment": settings.APP_ENV,
        "database": db_status,
        "firms": {
            "configured": firms_configured,
            "source": settings.FIRMS_SOURCE,
            "status": "READY_FOR_INGESTION" if firms_configured else "KEY_NOT_CONFIGURED"
        }
    }
