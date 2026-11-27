"""
AgniSense AI — FastAPI Application Entrypoint
Industrial thermal anomaly monitoring and NASA FIRMS active fire intelligence API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.config import settings
from .api.v1.router import api_v1_router

app = FastAPI(
    title="AgniSense AI — Geospatial Intelligence API",
    description=(
        "Production backend for NASA FIRMS VIIRS active thermal anomaly ingestion, "
        "PostGIS spatial indexing, and industrial facility baseline monitoring."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API v1 endpoints
app.include_router(api_v1_router)


@app.get("/", summary="Root API Index", tags=["Root"])
def root():
    """Returns basic service information and documentation link."""
    return {
        "service": "AgniSense AI Backend API",
        "version": "1.0.0",
        "documentation": "/docs",
        "api_v1": "/api/v1",
        "health": "/api/v1/health"
    }
