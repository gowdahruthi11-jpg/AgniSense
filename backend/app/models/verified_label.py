"""
AgniSense AI — Verified Label Model
Represents independently verified ground truth and reference labels stored in PostgreSQL/PostGIS.
Hard rule: Model accuracy is reported only on the verified_labels table, never on weak labels.
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Float,
    DateTime,
    Index,
    ForeignKey,
    CheckConstraint
)
from geoalchemy2 import Geometry
from ..core.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class VerifiedLabel(Base):
    """
    Independently verified ground-truth and reference labels.
    Weak labels ('WEAK_LABEL') are strictly prohibited from this table by database constraint.
    """
    __tablename__ = "verified_labels"

    id = Column(String(36), primary_key=True, default=generate_uuid)

    # Reference to event
    event_id = Column(String(36), ForeignKey("thermal_events.id", ondelete="CASCADE"), nullable=True, index=True)
    source_event_id = Column(String(128), nullable=False, index=True)

    # Spatial coordinates (WGS84)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Verified classification (e.g. GAS_FLARE, INDUSTRIAL_FIRE, MINING, WILDFIRE)
    label = Column(String(64), nullable=False, index=True)

    # Must be DIRECT_GROUND_TRUTH or REFERENCE_LABEL. WEAK_LABEL is strictly forbidden.
    label_type = Column(String(64), nullable=False, index=True)
    label_source = Column(String(128), nullable=False)
    label_confidence = Column(Float, nullable=False, default=1.0)

    # Independent reference catalog traceability
    reference_id = Column(String(128), nullable=True)
    reference_version = Column(String(64), nullable=True)
    match_distance_km = Column(Float, nullable=True)

    # Verification provenance
    verified_by = Column(String(128), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)

    # Spatial Point Geometry (EPSG:4326)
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
        CheckConstraint(
            "label_type IN ('DIRECT_GROUND_TRUTH', 'REFERENCE_LABEL')",
            name="chk_verified_labels_no_weak_labels"
        ),
        Index("ix_verified_labels_lat_lon", "latitude", "longitude"),
        Index("ix_verified_labels_label_type", "label", "label_type"),
    )

    def __repr__(self) -> str:
        return (
            f"<VerifiedLabel id={self.id} source_event_id={self.source_event_id} "
            f"label={self.label} type={self.label_type} source={self.label_source}>"
        )
