"""
AgniSense AI — Pydantic Schemas for ML Inference & TreeSHAP (Phase 4D)
Defines strict physical bounds, categorical validation, canonical 15-feature alignment,
and standardized response envelopes.
"""

from typing import Dict, Any, Optional, List, Literal
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
import math


class MLFeatureVector(BaseModel):
    """
    Exact 15 approved features in canonical schema order.
    Enforces physical limits, finite values, and forbids unexpected extra fields.
    """
    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees (WGS84)")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees (WGS84)")
    frp: float = Field(..., ge=0.0, le=2500.0, description="Fire Radiative Power in MW")
    bright_ti4: float = Field(..., ge=200.0, le=500.0, description="VIIRS I-4 375m brightness temperature in Kelvin")
    bright_t31: Optional[float] = Field(default=None, ge=150.0, le=400.0, description="VIIRS I-5 / M-13 brightness temperature in Kelvin (native NaN supported)")
    bright_differential: Optional[float] = Field(default=None, ge=-50.0, le=200.0, description="Differential temp (bright_ti4 - bright_t31) in Kelvin")
    confidence_encoded: int = Field(..., ge=0, le=2, description="Confidence level: 0=low, 1=nominal, 2=high")
    daynight_encoded: int = Field(..., ge=0, le=1, description="Day/Night indicator: 0=Day, 1=Night")
    facility_distance_km: Optional[float] = Field(default=None, ge=0.0, le=1000.0, description="Haversine distance to nearest industrial facility in km (None if unlinked)")
    is_within_facility: Optional[int] = Field(default=None, ge=0, le=1, description="Operational proximity flag: 1 if facility_distance_km <= 0.5 km, else 0. Does NOT represent geometric polygon containment. (None if no facility data available)")
    persistence_7d: int = Field(..., ge=0, le=100, description="Count of prior satellite passes within 1km over past 7 days (t < T)")
    persistence_30d: int = Field(..., ge=0, le=500, description="Count of prior satellite passes within 1km over past 30 days (t < T)")
    night_ratio: float = Field(..., ge=0.0, le=1.0, description="Ratio of historical night detections over past 30 days (t < T)")
    baseline_deviation: float = Field(..., ge=0.0, le=50.0, description="Ratio of current FRP over historical facility baseline mean (t < T)")
    land_cover_code: Optional[int] = Field(default=None, ge=0, le=255, description="ESA WorldCover 10m land cover class code (None if unintegrated)")

    @field_validator(
        "latitude", "longitude", "frp", "bright_ti4", "bright_t31",
        "bright_differential", "facility_distance_km", "night_ratio", "baseline_deviation"
    )
    @classmethod
    def validate_finite_floats(cls, v: Optional[float]) -> Optional[float]:
        """Ensures floating-point numbers are finite (rejecting Inf, -Inf, NaN)."""
        if v is not None:
            if math.isinf(v) or math.isnan(v):
                raise ValueError("Floating-point values must be finite (NaN and Inf are forbidden in this field)")
        return v

    @model_validator(mode="after")
    def compute_differential_if_missing(self) -> "MLFeatureVector":
        """If bright_differential is omitted but bright_t31 is provided, auto-calculates difference."""
        if self.bright_differential is None and self.bright_t31 is not None:
            self.bright_differential = round(self.bright_ti4 - self.bright_t31, 2)
        return self

    def to_ordered_list(self) -> List[Any]:
        """Converts into exact canonical 15-feature list aligned with APPROVED_FEATURE_COLUMNS."""
        return [
            self.latitude,
            self.longitude,
            self.frp,
            self.bright_ti4,
            self.bright_t31,
            self.bright_differential,
            self.confidence_encoded,
            self.daynight_encoded,
            self.facility_distance_km,
            self.is_within_facility,
            self.persistence_7d,
            self.persistence_30d,
            self.night_ratio,
            self.baseline_deviation,
            self.land_cover_code
        ]

    def to_dict(self) -> Dict[str, Any]:
        """Returns ordered feature dictionary."""
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "frp": self.frp,
            "bright_ti4": self.bright_ti4,
            "bright_t31": self.bright_t31,
            "bright_differential": self.bright_differential,
            "confidence_encoded": self.confidence_encoded,
            "daynight_encoded": self.daynight_encoded,
            "facility_distance_km": self.facility_distance_km,
            "is_within_facility": self.is_within_facility,
            "persistence_7d": self.persistence_7d,
            "persistence_30d": self.persistence_30d,
            "night_ratio": self.night_ratio,
            "baseline_deviation": self.baseline_deviation,
            "land_cover_code": self.land_cover_code
        }


# ============================================================================
# INFERENCE REQUEST & RESPONSE SCHEMAS
# ============================================================================

class BinaryPredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: MLFeatureVector


class MulticlassPredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    features: MLFeatureVector


class ExplainRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_type: Literal["binary", "multiclass"] = Field(
        default="binary",
        description="Target model to explain: 'binary' (GAS_FLARE vs NON_FLARE) or 'multiclass'"
    )
    features: MLFeatureVector
    event_id: Optional[str] = Field(default=None, description="Optional caller-supplied event identifier")


class CombinedAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: Optional[str] = Field(default=None, description="Lookup event from backend database/historical catalog")
    features: Optional[MLFeatureVector] = Field(default=None, description="Direct feature vector for analysis")

    @model_validator(mode="after")
    def validate_either_event_or_features(self) -> "CombinedAnalyzeRequest":
        if self.event_id is None and self.features is None:
            raise ValueError("Either 'event_id' or 'features' must be provided.")
        return self


class ModelMetadata(BaseModel):
    name: str
    version: str = "1.0.0"
    status: str = "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    features_count: int = 15


class BinaryPredictionBody(BaseModel):
    predicted_class: str
    probability: float
    probabilities: Dict[str, float]


class BinaryPredictResponse(BaseModel):
    model: ModelMetadata
    prediction: BinaryPredictionBody
    data_mode: str = "REAL_INFERENCE"


class MulticlassPredictionBody(BaseModel):
    predicted_class: str
    probability: float
    probabilities: Dict[str, float]


class MulticlassPredictResponse(BaseModel):
    model: ModelMetadata
    prediction: MulticlassPredictionBody
    data_mode: str = "REAL_INFERENCE"


class SHAPContribution(BaseModel):
    feature: str
    shap_value: float
    interpretation: Optional[str] = None


class ExplainResponse(BaseModel):
    event_id: str
    model_type: str
    model_version: str
    predicted_class: str
    predicted_probability: float
    base_value: float
    margin: float
    additivity_verified: bool
    feature_values: Dict[str, Optional[float]]
    shap_values: Optional[Dict[str, float]] = None
    class_order: Optional[List[str]] = None
    class_probabilities: Optional[Dict[str, float]] = None
    top_positive_features: List[Dict[str, Any]]
    top_negative_features: List[Dict[str, Any]]
    per_class_shap: Optional[Dict[str, Any]] = None
    explanation_scope: str = "XGBoost Classification Contribution (Strictly separate from 0-100 Risk Score)"
    data_mode: str = "REAL_INFERENCE"


class RiskFactorContributionSchema(BaseModel):
    factor: str
    raw_value: str
    normalized_value: float
    effective_weight: float
    points_contribution: float
    description: str


class RiskAssessmentSchema(BaseModel):
    score: int
    level: str
    method: str = "deterministic_risk_engine"
    contributions: List[RiskFactorContributionSchema]


class AnomalyAssessmentSchema(BaseModel):
    status: str
    is_anomaly: bool
    baseline_deviation: Optional[float] = None
    baseline_available: bool = True
    baseline_status: str = "AVAILABLE"
    method: str = "historical_baseline"
    description: Optional[str] = None


class CombinedAnalyzeResponse(BaseModel):
    event: Dict[str, Any]
    classification: Dict[str, Any]
    explanation: Dict[str, Any]
    risk: RiskAssessmentSchema
    anomaly: AnomalyAssessmentSchema
    model_status: str = "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    data_mode: str = "REAL_INFERENCE"
    scientific_disclaimer: str = (
        "Classification probability != Risk score != SHAP attribution != Anomaly score. "
        "The deterministic physical heuristic outperformed XGBoost on small-sample spatial evaluations."
    )


class MLHealthResponse(BaseModel):
    status: str
    binary_model: str
    multiclass_model: str
    xgboost_version: str
    shap_version: str
    feature_count: int = 15
    model_status: str = "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    artifact_availability: Dict[str, bool]


# ============================================================================
# PHASE 6: REAL EVENT PIPELINE & FEATURE PROVENANCE SCHEMAS
# ============================================================================

class FeatureProvenanceItem(BaseModel):
    feature: str
    value: Optional[Any] = None
    source: str
    provenance_type: Literal[
        "DIRECT_SOURCE",
        "DERIVED_FROM_SOURCE",
        "POSTGIS_SPATIAL",
        "HISTORICAL_TEMPORAL",
        "WORLDCOVER",
        "UNAVAILABLE"
    ]
    derived: bool = False
    available: bool = True
    note: Optional[str] = None


class RealEventFeaturesPayload(BaseModel):
    values: Dict[str, Optional[Any]]
    provenance: List[FeatureProvenanceItem]


class RealEventMetadata(BaseModel):
    event_id: str
    source: str
    source_event_id: Optional[str] = None
    acq_datetime: str
    latitude: float
    longitude: float
    satellite: Optional[str] = None
    instrument: Optional[str] = None


class WorldCoverContextSchema(BaseModel):
    available: bool
    class_code: Optional[int] = None
    class_label: Optional[str] = None
    dataset_version: str = "2021_v200"
    resolution_m: int = 10
    source: str = "ESA_WORLDCOVER"
    lookup_status: str = "AVAILABLE"
    tile_name: Optional[str] = None
    note: Optional[str] = None


class RealEventAnalysisResponse(BaseModel):
    event: RealEventMetadata
    features: RealEventFeaturesPayload
    classification: Dict[str, Any]
    explanation: Dict[str, Any]
    risk: RiskAssessmentSchema
    anomaly: AnomalyAssessmentSchema
    worldcover: Optional[WorldCoverContextSchema] = None
    data_mode: str = "REAL"
    model_status: str = "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    scientific_disclaimer: str = (
        "XGBoost is a preliminary research/hackathon prototype trained on small-sample spatial evaluations. "
        "Classification probability != Risk score != SHAP attribution != Anomaly score. "
        "ESA WorldCover provides supporting land-cover surface context, not fire ground truth."
    )
