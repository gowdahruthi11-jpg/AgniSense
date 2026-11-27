"""
AgniSense AI — Database Session & Engine
SQLAlchemy engine configuration with graceful offline degradation.
"""

from typing import Generator, Optional
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from .config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()

_engine = None
_SessionLocal = None


def get_engine():
    """Initializes and returns SQLAlchemy engine if DATABASE_URL is configured."""
    global _engine
    if _engine is not None:
        return _engine

    if not settings.is_database_configured():
        logger.warning("DATABASE_URL is not configured. Database operations will be unavailable.")
        return None

    try:
        _engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            echo=settings.DEBUG
        )
        return _engine
    except Exception as exc:
        logger.error(f"Failed to create database engine: {exc}")
        return None


def get_session_factory():
    """Returns the sessionmaker instance."""
    global _SessionLocal
    if _SessionLocal is not None:
        return _SessionLocal

    engine = get_engine()
    if engine is None:
        return None

    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal


def get_db() -> Generator[Optional[Session], None, None]:
    """
    FastAPI dependency yielding a database session.
    Yields None if database is not configured or unavailable.
    """
    factory = get_session_factory()
    if factory is None:
        yield None
        return

    session = factory()
    try:
        yield session
    finally:
        session.close()


def check_db_connection() -> dict:
    """
    Tests database connectivity and PostGIS extension status.
    Returns status dictionary for health check endpoints.
    """
    if not settings.is_database_configured():
        return {
            "connected": False,
            "status": "unconfigured",
            "message": "DATABASE_URL environment variable is not set."
        }

    engine = get_engine()
    if engine is None:
        return {
            "connected": False,
            "status": "engine_error",
            "message": "Could not initialize database engine."
        }

    try:
        with engine.connect() as conn:
            # Check basic query
            conn.execute(text("SELECT 1"))

            # Check for PostGIS extension
            postgis_installed = False
            try:
                res = conn.execute(text("SELECT PostGIS_Version()")).scalar()
                postgis_installed = True
                version = str(res)
            except Exception:
                version = "PostGIS extension not installed"

            return {
                "connected": True,
                "status": "connected",
                "postgis": postgis_installed,
                "postgis_version": version
            }
    except Exception as exc:
        return {
            "connected": False,
            "status": "disconnected",
            "message": f"Connection failed: {str(exc)}"
        }


def init_db():
    """Initializes tables using SQLAlchemy metadata."""
    engine = get_engine()
    if engine is not None:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
