"""
AgniSense AI — Thermal Event Model
Represents NASA FIRMS active thermal detections with PostGIS spatial geometry.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Float,
    DateTime,
    Index,
    UniqueConstraint
)
from geoalchemy2 import Geometry
from ..core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class ThermalEvent(Base):
    __tablename__ = "thermal_events"

    # Internal primary key
    id = Column(String(36), primary_key=True, default=generate_uuid)

    # NASA FIRMS Source metadata
    source = Column(String(64), nullable=False, index=True)
    source_event_id = Column(String(128), nullable=False, index=True)

    # Spatial Coordinates (WGS84)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Temporal Acquisition
    acq_datetime = Column(DateTime(timezone=True), nullable=False, index=True)

    # Satellite & Sensor telemetry
    satellite = Column(String(32), nullable=False)
    instrument = Column(String(32), nullable=False)
    confidence = Column(String(32), nullable=False)

    # Physical Radiance & Brightness
    bright_ti4 = Column(Float, nullable=False)  # I-4 channel brightness temp (Kelvin)
    bright_t31 = Column(Float, nullable=True)   # I-5 / M-13 channel temp (Kelvin)
    frp = Column(Float, nullable=False)         # Fire Radiative Power (MW)
    daynight = Column(String(1), nullable=False) # 'D' for Day, 'N' for Night

    # Spatial Geometry Point (EPSG:4326)
    geom = Column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True
    )

    # Ingestion record timestamp
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Constraints & Indexes
    __table_args__ = (
        UniqueConstraint("source", "source_event_id", name="uq_source_event_id"),
        Index("ix_events_lat_lon", "latitude", "longitude"),
        Index("ix_events_source_datetime", "source", "acq_datetime"),
    )

    def __repr__(self) -> str:
        return (
            f"<ThermalEvent id={self.id} source={self.source} "
            f"lat={self.latitude} lon={self.longitude} frp={self.frp}MW "
            f"acq={self.acq_datetime}>"
        )
