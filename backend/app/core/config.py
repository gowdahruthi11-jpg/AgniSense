"""
AgniSense AI — Core Configuration
Typed settings management via Pydantic Settings.
"""

from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application metadata
    APP_NAME: str = "AgniSense AI Backend"
    APP_ENV: str = Field(default="development", description="development, staging, production")
    DEBUG: bool = False

    # Database Configuration (PostgreSQL + PostGIS)
    DATABASE_URL: Optional[str] = Field(
        default=None,
        description="PostgreSQL + PostGIS connection string: postgresql+psycopg://user:pass@host:5432/db"
    )

    # NASA FIRMS Ingestion Configuration
    # Free MAP_KEY obtained at https://firms.modaps.eosdis.nasa.gov/api/map_key/
    FIRMS_MAP_KEY: Optional[str] = Field(
        default=None,
        description="NASA FIRMS API Map Key. Must be provided for live FIRMS ingestion."
    )
    FIRMS_SOURCE: str = Field(
        default="VIIRS_NOAA20_NRT",
        description="Default FIRMS active thermal sensor instrument feed"
    )
    FIRMS_BASE_URL: str = Field(
        default="https://firms.modaps.eosdis.nasa.gov",
        description="NASA FIRMS API base endpoint"
    )

    # CORS Allowed Origins
    CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Comma-separated list of allowed CORS origins"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Returns parsed list of allowed CORS origins."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def is_firms_configured(self) -> bool:
        """Checks whether a valid non-empty FIRMS MAP_KEY has been configured."""
        return bool(self.FIRMS_MAP_KEY and len(self.FIRMS_MAP_KEY.strip()) > 5)

    def is_database_configured(self) -> bool:
        """Checks whether DATABASE_URL is configured."""
        return bool(self.DATABASE_URL and len(self.DATABASE_URL.strip()) > 5)


# Global settings singleton
settings = Settings()
