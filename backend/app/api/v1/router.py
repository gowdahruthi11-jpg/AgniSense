"""
AgniSense AI — API v1 Router
Aggregates all API v1 endpoints under a unified router.
"""

from fastapi import APIRouter
from .endpoints import health, events, facilities, analytics, ml
from app.api.sentinel2_routes import router as sentinel2_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(health.router, tags=["Health"])
api_v1_router.include_router(events.router, prefix="/events", tags=["Thermal Events"])
api_v1_router.include_router(facilities.router, prefix="/facilities", tags=["Facilities"])
api_v1_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_v1_router.include_router(ml.router, prefix="/ml", tags=["Machine Learning Inference"])
api_v1_router.include_router(sentinel2_router, tags=["Sentinel-2 Optical Context"])

