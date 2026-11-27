"""
AgniSense AI — Machine Learning Feature Engineering Module
Deterministic feature calculation, geospatial distance computation, and physical signal transformations.
"""

import math
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
from .feature_schema import validate_feature_dict, LABEL_RULE_COLUMNS

__all__ = [
    "LABEL_RULE_COLUMNS",
    "calculate_haversine_distance_km",
    "encode_confidence",
    "encode_daynight",
    "extract_radiance_features",
    "calculate_facility_proximity_features",
    "calculate_persistence_features",
    "calculate_leak_free_persistence",
    "calculate_baseline_deviation_feature",
    "calculate_leak_free_baseline_deviation",
    "build_feature_vector",
]


def calculate_haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes great-circle distance between two points on Earth using the Haversine formula.
    Returns distance in kilometers.
    """
    R = 6371.0  # Earth radius in kilometers

    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 3)


def encode_confidence(confidence_val: Any) -> int:
    """
    Encodes VIIRS active fire confidence into an ordinal integer.
    'low' -> 0, 'nominal' / 'l' -> 1, 'high' / 'h' -> 2
    """
    if isinstance(confidence_val, (int, float)):
        # Numeric percentage (MODIS 0-100 style)
        if confidence_val < 30:
            return 0
        elif confidence_val < 80:
            return 1
        return 2

    c_str = str(confidence_val).strip().lower()
    if c_str in ("low", "l"):
        return 0
    elif c_str in ("high", "h"):
        return 2
    # Default nominal
    return 1


def encode_daynight(daynight_val: Any) -> int:
    """
    Encodes solar day/night illumination regime.
    'D' / Day -> 0, 'N' / Night -> 1
    """
    d_str = str(daynight_val).strip().upper()
    return 1 if d_str == "N" else 0


def extract_radiance_features(
    frp: float,
    bright_ti4: float,
    bright_t31: Optional[float] = None
) -> Dict[str, Optional[float]]:
    """
    Extracts and standardizes thermal radiance telemetry.
    Computes brightness differential (I-4 minus I-5) when both channels exist.
    """
    frp_clean = max(0.0, float(frp))
    ti4_clean = float(bright_ti4)

    t31_clean = float(bright_t31) if bright_t31 is not None else None
    differential = round(ti4_clean - t31_clean, 2) if t31_clean is not None else None

    return {
        "frp": frp_clean,
        "bright_ti4": ti4_clean,
        "bright_t31": t31_clean,
        "bright_differential": differential,
    }


def calculate_facility_proximity_features(
    event_lat: float,
    event_lon: float,
    facilities: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Determines distance to nearest registered industrial facility and evaluates
    whether the event falls within an active industrial complex boundary (<= 0.5 km).
    """
    if not facilities:
        return {
            "facility_distance_km": 99.0,
            "is_within_facility": 0,
            "nearest_facility_id": None,
            "nearest_facility_name": None
        }

    min_dist = float("inf")
    nearest_fac = None

    for fac in facilities:
        fac_lat = fac.get("latitude")
        fac_lon = fac.get("longitude")
        if fac_lat is None or fac_lon is None:
            continue
        dist = calculate_haversine_distance_km(event_lat, event_lon, fac_lat, fac_lon)
        if dist < min_dist:
            min_dist = dist
            nearest_fac = fac

    if nearest_fac is None:
        return {
            "facility_distance_km": 99.0,
            "is_within_facility": 0,
            "nearest_facility_id": None,
            "nearest_facility_name": None
        }

    return {
        "facility_distance_km": min_dist,
        "is_within_facility": 1 if min_dist <= 0.5 else 0,
        "nearest_facility_id": nearest_fac.get("id"),
        "nearest_facility_name": nearest_fac.get("name")
    }


def calculate_persistence_features(
    persistence_7d: Optional[int] = None,
    persistence_30d: Optional[int] = None,
    night_ratio: Optional[float] = None
) -> Dict[str, Any]:
    """
    Extracts temporal recurrence signals representing persistent industrial flaring.
    """
    p7 = max(0, min(7, int(persistence_7d))) if persistence_7d is not None else 1
    p30 = max(0, min(30, int(persistence_30d))) if persistence_30d is not None else p7
    nr = max(0.0, min(1.0, float(night_ratio))) if night_ratio is not None else 0.0

    return {
        "persistence_7d": p7,
        "persistence_30d": p30,
        "night_ratio": round(nr, 3)
    }


def calculate_leak_free_persistence(
    event_lat: float,
    event_lon: float,
    event_dt: datetime,
    historical_events: List[Dict[str, Any]],
    spatial_radius_km: float = 1.0
) -> Dict[str, Any]:
    """
    Computes 7-day and 30-day persistence and night-ratio strictly using observations with t < event_dt.
    The current event (t = event_dt) and any future events (t > event_dt) are strictly excluded,
    guaranteeing zero temporal lookahead leakage.
    """
    p7_dates = set()
    p30_dates = set()
    total_prior_in_window = 0
    night_prior_in_window = 0

    for prev in historical_events:
        prev_dt = prev.get("acq_datetime")
        if not prev_dt:
            continue
        # Strict temporal lookahead guard: must be strictly in the past (t < event_dt)
        if prev_dt >= event_dt:
            continue

        # Spatial coincidence within radius
        prev_lat = float(prev["latitude"])
        prev_lon = float(prev["longitude"])
        dist = calculate_haversine_distance_km(event_lat, event_lon, prev_lat, prev_lon)
        if dist > spatial_radius_km:
            continue

        delta_seconds = (event_dt - prev_dt).total_seconds()
        delta_days = delta_seconds / 86400.0

        if delta_days <= 30.0:
            date_str = prev_dt.strftime("%Y-%m-%d")
            p30_dates.add(date_str)
            total_prior_in_window += 1
            if str(prev.get("daynight", "D")).upper() == "N":
                night_prior_in_window += 1

            if delta_days <= 7.0:
                p7_dates.add(date_str)

    p7 = min(7, len(p7_dates))
    p30 = min(30, len(p30_dates))
    nr = (night_prior_in_window / total_prior_in_window) if total_prior_in_window > 0 else 0.0

    return {
        "persistence_7d": p7,
        "persistence_30d": p30,
        "night_ratio": round(nr, 3)
    }


def calculate_baseline_deviation_feature(
    current_count: Optional[float] = None,
    historical_mean: Optional[float] = None,
    raw_deviation: Optional[float] = None
) -> float:
    """
    Calculates historical baseline surge multiple: current_rate / historical_mean.
    Guards against zero-division with an epsilon of 1e-4.
    Defaults to 1.0 (baseline parity) if historical counts are missing.
    """
    if raw_deviation is not None:
        return max(0.0, round(float(raw_deviation), 2))

    if current_count is not None and historical_mean is not None:
        effective_mean = max(float(historical_mean), 1e-4)
        return max(0.0, round(float(current_count) / effective_mean, 2))

    return 1.0


def calculate_leak_free_baseline_deviation(
    event_frp: float,
    event_dt: datetime,
    facility_id: Optional[str],
    facility_detections_history: List[Dict[str, Any]]
) -> float:
    """
    Calculates historical baseline deviation ratio strictly using facility detections with t < event_dt.
    Guarantees that future detection surges cannot leak back to alter the baseline deviation of past events.
    """
    if not facility_id or not facility_detections_history:
        return 1.0

    prior_frps = []
    for prev in facility_detections_history:
        prev_dt = prev.get("acq_datetime")
        if not prev_dt or prev_dt >= event_dt:
            continue
        prev_fac = prev.get("facility_id", prev.get("nearest_facility_id"))
        if prev_fac == facility_id:
            prior_frps.append(float(prev.get("frp", 0.0)))

    if not prior_frps:
        return 1.0

    historical_mean = sum(prior_frps) / len(prior_frps)
    effective_mean = max(historical_mean, 1e-4)
    return max(0.0, round(event_frp / effective_mean, 2))


def build_feature_vector(
    event_data: Dict[str, Any],
    facilities: Optional[List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Assembles a complete, validated ML feature vector from a raw observation record.
    Enforces target leakage checks and physical plausibility validation.
    """
    lat = float(event_data["latitude"])
    lon = float(event_data["longitude"])

    # 1. Radiance
    radiance = extract_radiance_features(
        frp=event_data.get("frp", event_data.get("thermalIntensity", 0.0)),
        bright_ti4=event_data.get("bright_ti4", event_data.get("brightnessTemperature", 300.0)),
        bright_t31=event_data.get("bright_t31")
    )

    # 2. Encodings
    conf_encoded = encode_confidence(event_data.get("confidence", "nominal"))
    dn_encoded = encode_daynight(event_data.get("daynight", event_data.get("dayNight", "D")))

    # 3. Geospatial proximity
    if "facility_distance_km" in event_data or "facilityDistanceKm" in event_data:
        dist = float(event_data.get("facility_distance_km", event_data.get("facilityDistanceKm", 99.0)))
        prox = {
            "facility_distance_km": dist,
            "is_within_facility": 1 if dist <= 0.5 else 0
        }
    elif facilities:
        prox_full = calculate_facility_proximity_features(lat, lon, facilities)
        prox = {
            "facility_distance_km": prox_full["facility_distance_km"],
            "is_within_facility": prox_full["is_within_facility"]
        }
    else:
        prox = {
            "facility_distance_km": 99.0,
            "is_within_facility": 0
        }

    # 4. Temporal persistence
    persistence = calculate_persistence_features(
        persistence_7d=event_data.get("persistence7d", event_data.get("persistence_7d")),
        persistence_30d=event_data.get("persistence30d", event_data.get("persistence_30d")),
        night_ratio=event_data.get("dayNightRatio", event_data.get("night_ratio"))
    )

    # 5. Baseline deviation
    deviation = calculate_baseline_deviation_feature(
        raw_deviation=event_data.get("baselineDeviation", event_data.get("baseline_deviation")),
        current_count=event_data.get("currentDetectionsPerWeek"),
        historical_mean=event_data.get("baselineValue", event_data.get("baselineDetectionsPerWeek"))
    )

    # 6. Satellite Context (Optional optical / land cover)
    land_cover_raw = event_data.get("landCover", event_data.get("land_cover_code", 0))
    land_cover_code = 0
    if isinstance(land_cover_raw, int):
        land_cover_code = land_cover_raw
    elif isinstance(land_cover_raw, str):
        # Extract code if present e.g. "Code 50" -> 50
        if "50" in land_cover_raw or "industrial" in land_cover_raw.lower() or "built-up" in land_cover_raw.lower():
            land_cover_code = 50
        elif "40" in land_cover_raw or "crop" in land_cover_raw.lower():
            land_cover_code = 40
        elif "10" in land_cover_raw or "forest" in land_cover_raw.lower() or "tree" in land_cover_raw.lower():
            land_cover_code = 10

    ndvi = event_data.get("ndvi")
    if ndvi is not None:
        ndvi = round(float(ndvi), 3)

    raw_features = {
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "frp": radiance["frp"],
        "bright_ti4": radiance["bright_ti4"],
        "bright_t31": radiance["bright_t31"],
        "bright_differential": radiance["bright_differential"],
        "confidence_encoded": conf_encoded,
        "daynight_encoded": dn_encoded,
        "facility_distance_km": prox["facility_distance_km"],
        "is_within_facility": prox["is_within_facility"],
        "persistence_7d": persistence["persistence_7d"],
        "persistence_30d": persistence["persistence_30d"],
        "night_ratio": persistence["night_ratio"],
        "baseline_deviation": deviation,
        "land_cover_code": land_cover_code,
        "ndvi": ndvi,
    }

    # Run strict schema and anti-leakage validation
    return validate_feature_dict(raw_features)
