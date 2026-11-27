"""
AgniSense AI — Machine Learning Feature Schema & Anti-Leakage Guard
Strict definition of valid input features, physical bounds, provenance tiers,
and target leakage enforcement.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional, Set, List


class TargetLeakageError(ValueError):
    """Raised when a forbidden downstream target or decision variable contaminates features."""
    pass


class FeatureValidationError(ValueError):
    """Raised when a feature violates physical plausibility or coordinate bounds."""
    pass


# Target event classes
TARGET_CLASSES = [
    "INDUSTRIAL_FIRE",
    "GAS_FLARE",
    "MINING",
    "AGRICULTURAL_BURNING",
    "WILDFIRE",
]

# Explicit 5-tier label provenance hierarchy
LABEL_PROVENANCE_HIERARCHY: Dict[str, Dict[str, Any]] = {
    "DIRECT_GROUND_TRUTH": {
        "description": "Independently verified operational ground truth with exact coordinates and timestamps (e.g. verified industrial accident registry).",
        "eval_eligible": True,
        "training_eligible": True,
        "tier_weight": 1.0,
    },
    "REFERENCE_LABEL": {
        "description": "Validated independent scientific reference product with documented spatial-temporal matching criteria (e.g. NOAA VNF 3.0, MODIS MCD64A1, Global Mining Data).",
        "eval_eligible": True,
        "training_eligible": True,
        "tier_weight": 0.8,
    },
    "WEAK_LABEL": {
        "description": "Circumstantial, heuristic or seasonal association. Permitted ONLY for exploratory training. STRICTLY PROHIBITED in test/evaluation sets.",
        "eval_eligible": False,
        "training_eligible": True,
        "tier_weight": 0.3,
    },
    "UNLABELED": {
        "description": "Observation without verified independent reference or with unresolved candidate conflicts.",
        "eval_eligible": False,
        "training_eligible": False,
        "tier_weight": 0.0,
    },
    "DEMO_SYNTHETIC": {
        "description": "Demonstration fixtures and synthetic prototypes. Strictly quarantined from all ML training and evaluation.",
        "eval_eligible": False,
        "training_eligible": False,
        "tier_weight": 0.0,
    },
}

# Hard rule: columns in features.LABEL_RULE_COLUMNS must never be used as model inputs.
# These include all columns used in independent label construction, heuristic rules, and matching metadata.
LABEL_RULE_COLUMNS: List[str] = [
    "label",
    "label_type",
    "label_source",
    "label_confidence",
    "label_conflict",
    "conflicting_references",
    "reference_id",
    "reference_version",
    "match_distance_km",
    "match_time_delta_hours",
    "details",
    "heuristic_rule",
    "rule_match",
    "crop_harvest_season",
    "cropland_heuristic",
    "is_flare_candidate",
    "is_incident_candidate",
    "is_mining_candidate",
    "is_wildfire_candidate",
    "is_agriculture_candidate",
]

# Explicitly forbidden downstream decision variables and target labels
# These must NEVER appear in the ML feature vector
FORBIDDEN_LEAKAGE_COLUMNS: Set[str] = {
    "risk_score",
    "riskscore",
    "risk_level",
    "risklevel",
    "is_anomaly",
    "isanomaly",
    "classification",
    "classification_confidence",
    "classificationconfidence",
    "shap_features",
    "shapfeatures",
    "risk_contributions",
    "riskcontributions",
    "predicted_class",
    "target",
    *[col.lower() for col in LABEL_RULE_COLUMNS],
}


@dataclass(frozen=True)
class FeatureMetadata:
    """Metadata specification for each ML feature."""
    name: str
    dtype: str
    unit: str
    provenance_tier: str  # 'FIRMS_OBSERVATION', 'GEOSPATIAL_CONTEXT', 'TEMPORAL_CONTEXT', 'SATELLITE_CONTEXT'
    transformation: str
    native_field: Optional[str] = None
    source_product: str = "FIRMS"
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: Optional[List[Any]] = None
    missing_value_strategy: str = "EXPLICIT_NONE"
    description: str = ""


# Master feature registry with full scientific documentation
FEATURE_REGISTRY: Dict[str, FeatureMetadata] = {
    # ------------------------------------------------------------------------
    # TIER A: FIRMS SATELLITE OBSERVATIONS
    # ------------------------------------------------------------------------
    "frp": FeatureMetadata(
        name="frp",
        dtype="float",
        unit="MW",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Identity (MW)",
        min_value=0.0,
        max_value=2500.0,
        missing_value_strategy="REJECT_ROW",
        description="Fire Radiative Power measured by VIIRS 375m I-band channel."
    ),
    "bright_ti4": FeatureMetadata(
        name="bright_ti4",
        dtype="float",
        unit="Kelvin",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Identity (Kelvin)",
        min_value=250.0,
        max_value=450.0,
        missing_value_strategy="REJECT_ROW",
        description="Brightness temperature in VIIRS I-4 thermal channel (3.74-3.96 µm)."
    ),
    "bright_t31": FeatureMetadata(
        name="bright_t31",
        dtype="float",
        unit="Kelvin",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Identity (Kelvin) or differential",
        min_value=200.0,
        max_value=400.0,
        missing_value_strategy="PERMIT_NULL",
        description="Brightness temperature in VIIRS I-5 thermal channel (11.0-12.0 µm)."
    ),
    "bright_differential": FeatureMetadata(
        name="bright_differential",
        dtype="float",
        unit="Kelvin",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="bright_ti4 - bright_t31",
        min_value=-50.0,
        max_value=200.0,
        missing_value_strategy="PERMIT_NULL",
        description="Temperature differential highlighting sub-pixel high-temperature combustion."
    ),
    "confidence_encoded": FeatureMetadata(
        name="confidence_encoded",
        dtype="int",
        unit="Ordinal (0-2)",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Ordinal map: low=0, nominal=1, high=2",
        allowed_values=[0, 1, 2],
        missing_value_strategy="DEFAULT_ZERO",
        description="VIIRS algorithm detection confidence rating."
    ),
    "daynight_encoded": FeatureMetadata(
        name="daynight_encoded",
        dtype="int",
        unit="Binary (0=Day, 1=Night)",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Binary flag: 'D'->0, 'N'->1",
        allowed_values=[0, 1],
        missing_value_strategy="DEFAULT_ZERO",
        description="Overpass solar illumination regime."
    ),
    "latitude": FeatureMetadata(
        name="latitude",
        dtype="float",
        unit="Degrees North",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Coordinate normalization (WGS84)",
        min_value=-90.0,
        max_value=90.0,
        missing_value_strategy="REJECT_ROW",
        description="Spatial latitude coordinate."
    ),
    "longitude": FeatureMetadata(
        name="longitude",
        dtype="float",
        unit="Degrees East",
        provenance_tier="FIRMS_OBSERVATION",
        transformation="Coordinate normalization (WGS84)",
        min_value=-180.0,
        max_value=180.0,
        missing_value_strategy="REJECT_ROW",
        description="Spatial longitude coordinate."
    ),

    # ------------------------------------------------------------------------
    # TIER B: GEOSPATIAL CONTEXT (OSM Infrastructure)
    # ------------------------------------------------------------------------
    "facility_distance_km": FeatureMetadata(
        name="facility_distance_km",
        dtype="float",
        unit="Kilometers",
        provenance_tier="GEOSPATIAL_CONTEXT",
        transformation="Great-circle Haversine distance to nearest industrial site",
        min_value=0.0,
        max_value=20000.0,
        missing_value_strategy="SENTINEL_LARGE",  # 99.0 km if no facility nearby
        description="Distance to nearest registered industrial facility or refinery."
    ),
    "is_within_facility": FeatureMetadata(
        name="is_within_facility",
        dtype="int",
        unit="Binary (0/1)",
        provenance_tier="GEOSPATIAL_CONTEXT",
        transformation="Binary flag: 1 if facility_distance_km <= 0.5km, else 0",
        allowed_values=[0, 1],
        missing_value_strategy="DEFAULT_ZERO",
        description="Indicates whether hotspot falls within an industrial complex envelope."
    ),

    # ------------------------------------------------------------------------
    # TIER C: TEMPORAL & CONTEXTUAL DERIVED FEATURES
    # ------------------------------------------------------------------------
    "persistence_7d": FeatureMetadata(
        name="persistence_7d",
        dtype="int",
        unit="Days (0-7)",
        provenance_tier="TEMPORAL_CONTEXT",
        transformation="Rolling count of active detection days in 7-day window",
        min_value=0.0,
        max_value=7.0,
        missing_value_strategy="DEFAULT_ONE",
        description="Short-term combustion persistence."
    ),
    "persistence_30d": FeatureMetadata(
        name="persistence_30d",
        dtype="int",
        unit="Days (0-30)",
        provenance_tier="TEMPORAL_CONTEXT",
        transformation="Rolling count of active detection days in 30-day window",
        min_value=0.0,
        max_value=30.0,
        missing_value_strategy="DEFAULT_ONE",
        description="Medium-term combustion persistence."
    ),
    "night_ratio": FeatureMetadata(
        name="night_ratio",
        dtype="float",
        unit="Ratio (0.0 - 1.0)",
        provenance_tier="TEMPORAL_CONTEXT",
        transformation="Ratio of night overpasses to total overpasses in window",
        min_value=0.0,
        max_value=1.0,
        missing_value_strategy="DEFAULT_ZERO",
        description="Nighttime overpass proportion, highly correlated with continuous flaring."
    ),
    "baseline_deviation": FeatureMetadata(
        name="baseline_deviation",
        dtype="float",
        unit="Multiplier",
        provenance_tier="TEMPORAL_CONTEXT",
        transformation="current_rate / historical_mean",
        min_value=0.0,
        max_value=100.0,
        missing_value_strategy="DEFAULT_ONE",  # 1.0 if no historical baseline
        description="Surge multiple above historical facility weekly detection average."
    ),

    # ------------------------------------------------------------------------
    # TIER D: SATELLITE CONTEXT (WorldCover / Sentinel-2)
    # ------------------------------------------------------------------------
    "land_cover_code": FeatureMetadata(
        name="land_cover_code",
        dtype="int",
        unit="Categorical Code",
        provenance_tier="SATELLITE_CONTEXT",
        transformation="ESA WorldCover 10m grid classification code (e.g. 50=built-up, 40=cropland)",
        allowed_values=[10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100, 0],
        missing_value_strategy="DEFAULT_ZERO",
        description="Land cover class at coordinate (0 if unavailable)."
    ),
    "ndvi": FeatureMetadata(
        name="ndvi",
        dtype="float",
        unit="Index (-1.0 to 1.0)",
        provenance_tier="SATELLITE_CONTEXT",
        transformation="Sentinel-2 (B8 - B4) / (B8 + B4)",
        min_value=-1.0,
        max_value=1.0,
        missing_value_strategy="PERMIT_NULL",
        description="Normalized Difference Vegetation Index surrounding hotspot."
    ),
}


def check_for_target_leakage(feature_names: List[str]) -> None:
    """
    Asserts that no forbidden downstream target or decision variables exist in feature columns.
    Raises TargetLeakageError if contaminated.
    """
    for col in feature_names:
        normalized_col = col.strip().lower()
        if normalized_col in FORBIDDEN_LEAKAGE_COLUMNS:
            raise TargetLeakageError(
                f"CRITICAL TARGET LEAKAGE: Column '{col}' is a forbidden downstream decision "
                f"or target variable (e.g. risk score, anomaly flag, or ground-truth label). "
                f"It cannot be used as an ML training feature."
            )


def validate_feature_dict(features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates physical plausibility, coordinate bounds, and target leakage for a feature dictionary.
    Returns the validated dictionary.
    """
    # 1. Check for target leakage
    check_for_target_leakage(list(features.keys()))

    # 2. Check coordinate physical plausibility
    lat = features.get("latitude")
    if lat is not None:
        if not isinstance(lat, (int, float)) or not (-90.0 <= lat <= 90.0):
            raise FeatureValidationError(f"Latitude {lat} is outside physical bounds [-90, 90]")

    lon = features.get("longitude")
    if lon is not None:
        if not isinstance(lon, (int, float)) or not (-180.0 <= lon <= 180.0):
            raise FeatureValidationError(f"Longitude {lon} is outside physical bounds [-180, 180]")

    # 3. Check FRP
    frp = features.get("frp")
    if frp is not None:
        if not isinstance(frp, (int, float)) or frp < 0.0:
            raise FeatureValidationError(f"FRP {frp} must be non-negative")

    # 4. Check brightness temperature
    ti4 = features.get("bright_ti4")
    if ti4 is not None:
        if not isinstance(ti4, (int, float)) or not (200.0 <= ti4 <= 500.0):
            raise FeatureValidationError(f"Brightness Ti4 {ti4}K is outside plausible physical range [200, 500]")

    # 5. Check facility distance
    dist = features.get("facility_distance_km")
    if dist is not None:
        if not isinstance(dist, (int, float)) or dist < 0.0:
            raise FeatureValidationError(f"Facility distance {dist}km must be non-negative")

    return features
