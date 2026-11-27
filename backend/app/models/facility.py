"""
AgniSense AI — Industrial Facility Model
Represents industrial infrastructure assets (OSM/registered facilities).
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Float,
    DateTime,
    Index
)
from geoalchemy2 import Geometry
from ..core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(String(64), primary_key=True, default=generate_uuid)
    name = Column(String(256), nullable=False, index=True)

    # Spatial Location (WGS84)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Origin and external identifier
    source = Column(String(64), nullable=False, default="OSM")  # e.g. OSM, REGULATORY
    source_id = Column(String(128), nullable=True)             # e.g. osm_way_84920194

    # Spatial Geometry Point (EPSG:4326)
    geom = Column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        Index("ix_facilities_lat_lon", "latitude", "longitude"),
    )

    def __repr__(self) -> str:
        return f"<Facility id={self.id} name={self.name} lat={self.latitude} lon={self.longitude}>"
