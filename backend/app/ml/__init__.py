"""
AgniSense AI — Machine Learning Pipeline Package
Feature engineering, schema enforcement, anti-leakage guards, and dataset splitters.
"""

from .feature_schema import (
    TARGET_CLASSES,
    FORBIDDEN_LEAKAGE_COLUMNS,
    FEATURE_REGISTRY,
    FeatureMetadata,
    TargetLeakageError,
    validate_feature_dict
)
from .features import (
    extract_radiance_features,
    encode_confidence,
    encode_daynight,
    calculate_haversine_distance_km,
    calculate_facility_proximity_features,
    calculate_persistence_features,
    calculate_baseline_deviation_feature,
    build_feature_vector
)
from .dataset import (
    MLRecord,
    GroupedSpatialSplitter,
    TemporalSplitter,
    filter_valid_training_records
)

__all__ = [
    "TARGET_CLASSES",
    "FORBIDDEN_LEAKAGE_COLUMNS",
    "FEATURE_REGISTRY",
    "FeatureMetadata",
    "TargetLeakageError",
    "validate_feature_dict",
    "extract_radiance_features",
    "encode_confidence",
    "encode_daynight",
    "calculate_haversine_distance_km",
    "calculate_facility_proximity_features",
    "calculate_persistence_features",
    "calculate_baseline_deviation_feature",
    "build_feature_vector",
    "MLRecord",
    "GroupedSpatialSplitter",
    "TemporalSplitter",
    "filter_valid_training_records"
]
