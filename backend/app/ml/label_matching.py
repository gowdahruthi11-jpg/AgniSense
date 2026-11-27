"""
AgniSense AI — Independent Label Construction & Conflict Matching Engine
Deterministic spatial-temporal matching against independent reference sources:
- NOAA VIIRS Nightfire (VNF 3.0) Gas Flare Catalog
- Official Industrial Incident Registries (CSB / eMARS)
- Global Mining Footprints (Maus et al. / OSM)
- MODIS MCD64A1 Burned Area Perimeters

Enforces explicit conflict handling, auditability, and weak label segregation.
"""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
import math
import logging
from .features import calculate_haversine_distance_km

logger = logging.getLogger(__name__)


@dataclass
class CandidateMatch:
    """Audit representation of an independent reference match."""
    label: str
    label_source: str
    label_type: str              # 'DIRECT_GROUND_TRUTH', 'REFERENCE_LABEL', 'WEAK_LABEL'
    label_confidence: float
    match_distance_km: float
    match_time_delta_hours: float
    reference_id: str
    reference_version: str
    details: Dict[str, Any]


def match_vnf_flares(
    lat: float,
    lon: float,
    is_night: int,
    vnf_clusters: List[Dict[str, Any]],
    max_dist_km: float = 0.75
) -> Optional[CandidateMatch]:
    """
    Matches observation against NOAA VIIRS Nightfire (VNF 3.0) persistent gas flaring clusters.
    Requires: Night overpass (is_night == 1) and spatial tolerance <= max_dist_km.
    """
    if not is_night:
        return None

    best_match = None
    min_dist = float("inf")

    for cluster in vnf_clusters:
        c_lat = float(cluster["latitude"])
        c_lon = float(cluster["longitude"])
        dist = calculate_haversine_distance_km(lat, lon, c_lat, c_lon)

        if dist <= max_dist_km and dist < min_dist:
            min_dist = dist
            best_match = CandidateMatch(
                label="GAS_FLARE",
                label_source="VNF_REFERENCE",
                label_type="REFERENCE_LABEL",
                label_confidence=float(cluster.get("confidence", 0.90)),
                match_distance_km=round(dist, 4),
                match_time_delta_hours=0.0,
                reference_id=cluster.get("cluster_id", "VNF_UNKNOWN"),
                reference_version=cluster.get("source_catalog", "NOAA_VNF_3.0"),
                details={
                    "combustion_temp_k": cluster.get("combustion_temperature_k"),
                    "radiant_heat_mw": cluster.get("radiant_heat_mw"),
                    "facility_name": cluster.get("name")
                }
            )

    return best_match


def match_industrial_incidents(
    lat: float,
    lon: float,
    acq_dt: Optional[datetime],
    incidents: List[Dict[str, Any]],
    max_dist_km: float = 0.50,
    max_time_delta_hours: float = 12.0
) -> Optional[CandidateMatch]:
    """
    Matches observation against official industrial incident registry reports.
    Requires: Spatial proximity <= max_dist_km and acquisition within incident time window (+/- max_time_delta_hours).
    """
    if not acq_dt:
        return None

    best_match = None
    min_dist = float("inf")

    for inc in incidents:
        i_lat = float(inc["latitude"])
        i_lon = float(inc["longitude"])
        dist = calculate_haversine_distance_km(lat, lon, i_lat, i_lon)

        if dist > max_dist_km:
            continue

        # Check temporal containment
        try:
            start_dt = datetime.fromisoformat(inc["incident_start_utc"].replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(inc["incident_end_utc"].replace("Z", "+00:00"))
        except Exception:
            continue

        # Delta in hours to window bounds
        if start_dt <= acq_dt <= end_dt:
            delta_hours = 0.0
        elif acq_dt < start_dt:
            delta_hours = (start_dt - acq_dt).total_seconds() / 3600.0
        else:
            delta_hours = (acq_dt - end_dt).total_seconds() / 3600.0

        if delta_hours <= max_time_delta_hours and dist < min_dist:
            min_dist = dist
            best_match = CandidateMatch(
                label="INDUSTRIAL_FIRE",
                label_source="INDUSTRIAL_INCIDENT_REFERENCE",
                label_type="REFERENCE_LABEL",
                label_confidence=float(inc.get("confidence", 0.95)),
                match_distance_km=round(dist, 4),
                match_time_delta_hours=round(delta_hours, 2),
                reference_id=inc.get("incident_id", "INC_UNKNOWN"),
                reference_version=inc.get("registry", "INDUSTRIAL_REGISTRY"),
                details={
                    "facility_name": inc.get("facility_name"),
                    "verification_source": inc.get("verification_source"),
                    "severity": inc.get("severity")
                }
            )

    return best_match


def match_mining_footprints(
    lat: float,
    lon: float,
    mines: List[Dict[str, Any]]
) -> Optional[CandidateMatch]:
    """
    Matches observation against documented global and local open-cast mining footprints.
    Requires: Containment within mine buffer radius.
    """
    best_match = None
    min_dist = float("inf")

    for mine in mines:
        m_lat = float(mine["centroid_latitude"])
        m_lon = float(mine["centroid_longitude"])
        radius = float(mine.get("radius_km", 1.0))
        dist = calculate_haversine_distance_km(lat, lon, m_lat, m_lon)

        if dist <= radius and dist < min_dist:
            min_dist = dist
            best_match = CandidateMatch(
                label="MINING",
                label_source="GLOBAL_MINING_REFERENCE",
                label_type="REFERENCE_LABEL",
                label_confidence=float(mine.get("confidence", 0.90)),
                match_distance_km=round(dist, 4),
                match_time_delta_hours=0.0,
                reference_id=mine.get("mine_id", "MINE_UNKNOWN"),
                reference_version=mine.get("source_dataset", "GLOBAL_MINING_2020"),
                details={
                    "mine_name": mine.get("name"),
                    "mineral": mine.get("mineral"),
                    "polygon_type": mine.get("polygon_type")
                }
            )

    return best_match


def match_wildfire_perimeters(
    lat: float,
    lon: float,
    acq_dt: Optional[datetime],
    wildfires: List[Dict[str, Any]],
    max_time_delta_days: float = 2.0
) -> Optional[CandidateMatch]:
    """
    Matches observation against MODIS MCD64A1 or GWIS burned area perimeters.
    Requires: Containment within burned area footprint and coincidence with burn dates (+/- max_time_delta_days).
    """
    best_match = None
    min_dist = float("inf")

    for wf in wildfires:
        w_lat = float(wf["centroid_latitude"])
        w_lon = float(wf["centroid_longitude"])
        radius = float(wf.get("radius_km", 2.0))
        dist = calculate_haversine_distance_km(lat, lon, w_lat, w_lon)

        if dist > radius:
            continue

        delta_hours = 0.0
        if acq_dt and "burn_date_start" in wf and "burn_date_end" in wf:
            try:
                b_start = datetime.fromisoformat(wf["burn_date_start"].replace("Z", "+00:00"))
                b_end = datetime.fromisoformat(wf["burn_date_end"].replace("Z", "+00:00"))
                if b_start <= acq_dt <= b_end:
                    delta_hours = 0.0
                elif acq_dt < b_start:
                    delta_hours = (b_start - acq_dt).total_seconds() / 3600.0
                else:
                    delta_hours = (acq_dt - b_end).total_seconds() / 3600.0
            except Exception:
                delta_hours = 0.0

            if delta_hours > (max_time_delta_days * 24.0):
                continue

        if dist < min_dist:
            min_dist = dist
            best_match = CandidateMatch(
                label="WILDFIRE",
                label_source="MCD64A1_REFERENCE",
                label_type="REFERENCE_LABEL",
                label_confidence=float(wf.get("confidence", 0.90)),
                match_distance_km=round(dist, 4),
                match_time_delta_hours=round(delta_hours, 2),
                reference_id=wf.get("fire_id", "WF_UNKNOWN"),
                reference_version=wf.get("sensor_product", "MODIS_MCD64A1"),
                details={
                    "fire_name": wf.get("name"),
                    "land_cover_type": wf.get("land_cover_type")
                }
            )

    return best_match


def match_and_reconcile_labels(
    event: Dict[str, Any],
    vnf_clusters: List[Dict[str, Any]],
    incidents: List[Dict[str, Any]],
    mines: List[Dict[str, Any]],
    wildfires: List[Dict[str, Any]],
    allow_weak_agricultural: bool = True
) -> Dict[str, Any]:
    """
    Evaluates an observation against all independent reference catalogs.
    Implements deterministic conflict detection and resolution.
    Returns enriched dictionary with label metadata without modifying original observation fields.
    """
    lat = float(event["latitude"])
    lon = float(event["longitude"])
    daynight = str(event.get("daynight", "D")).upper()
    is_night = 1 if daynight == "N" else 0

    acq_dt = event.get("acq_datetime")
    if isinstance(acq_dt, str):
        try:
            acq_dt = datetime.fromisoformat(acq_dt.replace("Z", "+00:00"))
        except Exception:
            acq_dt = None

    candidate_matches: List[CandidateMatch] = []

    # 1. Match NOAA VNF Gas Flares
    vnf_match = match_vnf_flares(lat, lon, is_night, vnf_clusters)
    if vnf_match:
        candidate_matches.append(vnf_match)

    # 2. Match Industrial Incidents
    inc_match = match_industrial_incidents(lat, lon, acq_dt, incidents)
    if inc_match:
        candidate_matches.append(inc_match)

    # 3. Match Mining Footprints
    mine_match = match_mining_footprints(lat, lon, mines)
    if mine_match:
        candidate_matches.append(mine_match)

    # 4. Match Wildfire Perimeters
    wf_match = match_wildfire_perimeters(lat, lon, acq_dt, wildfires)
    if wf_match:
        candidate_matches.append(wf_match)

    # -------------------------------------------------------------------------
    # CONFLICT RECONCILIATION & RESOLUTION
    # -------------------------------------------------------------------------
    distinct_classes = {m.label for m in candidate_matches}

    if len(distinct_classes) > 1:
        # Multiple contradictory reference labels!
        # Record conflict flag and preserve all candidates
        conflicts_serialized = [asdict(m) for m in candidate_matches]
        return {
            "label": "CONFLICTED",
            "label_source": "CONFLICTED_REFERENCES",
            "label_type": "UNLABELED",
            "label_confidence": 0.0,
            "label_conflict": True,
            "conflicting_references": conflicts_serialized,
            "match_distance_km": min(m.match_distance_km for m in candidate_matches),
            "match_time_delta_hours": min(m.match_time_delta_hours for m in candidate_matches),
            "reference_id": "CONFLICT",
            "reference_version": "CONFLICT_DETECTION_V1"
        }

    elif len(candidate_matches) >= 1:
        # Exactly one matched class (potentially supported by multiple records of same type)
        # Select highest confidence match
        best_match = max(candidate_matches, key=lambda m: m.label_confidence)
        return {
            "label": best_match.label,
            "label_source": best_match.label_source,
            "label_type": best_match.label_type,
            "label_confidence": best_match.label_confidence,
            "label_conflict": False,
            "conflicting_references": [],
            "match_distance_km": best_match.match_distance_km,
            "match_time_delta_hours": best_match.match_time_delta_hours,
            "reference_id": best_match.reference_id,
            "reference_version": best_match.reference_version
        }

    # -------------------------------------------------------------------------
    # NO REFERENCE MATCH FOUND: EVALUATE POTENTIAL WEAK LABEL OR UNLABELED
    # -------------------------------------------------------------------------
    # Strict Rule: DO NOT label as agricultural burning merely because landcover == cropland.
    # If circumstantial crop burn indicators exist, mark STRICTLY as WEAK_LABEL.
    land_cover = event.get("land_cover_code", event.get("worldcover_landcover_class", 0))
    is_cropland = (land_cover == 40)

    # If in rural cropland outside facility envelope and high daytime thermal signature in harvest month (Oct-Dec)
    month = acq_dt.month if acq_dt else None
    is_harvest_season = month in (10, 11, 12) if month else False

    if allow_weak_agricultural and is_cropland and is_harvest_season and not is_night:
        return {
            "label": "AGRICULTURAL_BURNING",
            "label_source": "CROPLAND_SEASONAL_HEURISTIC",
            "label_type": "WEAK_LABEL",
            "label_confidence": 0.35,
            "label_conflict": False,
            "conflicting_references": [],
            "match_distance_km": None,
            "match_time_delta_hours": None,
            "reference_id": "HEURISTIC_CROP_HARVEST",
            "reference_version": "WEAK_HEURISTIC_V1"
        }

    # Unlabeled observation
    return {
        "label": None,
        "label_source": "UNLABELED",
        "label_type": "UNLABELED",
        "label_confidence": 0.0,
        "label_conflict": False,
        "conflicting_references": [],
        "match_distance_km": None,
        "match_time_delta_hours": None,
        "reference_id": None,
        "reference_version": None
    }
