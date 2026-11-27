"""
Test Suite: Machine Learning Feature Engineering, Anti-Leakage Guards, and Dataset Splitters
Covers all requirements from Phase 4A Section 12.
"""

from datetime import datetime, timezone
import pytest
from app.ml.feature_schema import (
    check_for_target_leakage,
    validate_feature_dict,
    TargetLeakageError,
    FeatureValidationError,
    FORBIDDEN_LEAKAGE_COLUMNS,
    TARGET_CLASSES
)
from app.ml.features import (
    LABEL_RULE_COLUMNS,
    calculate_haversine_distance_km,
    encode_confidence,
    encode_daynight,
    extract_radiance_features,
    calculate_facility_proximity_features,
    calculate_persistence_features,
    calculate_baseline_deviation_feature,
    build_feature_vector
)
from app.ml.evaluate import assert_verified_labels_only
from app.ml.dataset import (
    MLRecord,
    GroupedSpatialSplitter,
    TemporalSplitter,
    filter_valid_training_records,
    build_ml_records_from_raw_events
)


# ----------------------------------------------------------------------------
# 1. FEATURE TRANSFORMATIONS & ENCODINGS
# ----------------------------------------------------------------------------

def test_haversine_distance_calculation():
    """Verifies great-circle Haversine distance computation."""
    # Distance between Dahej (21.7142, 72.5824) and Hazira (21.1120, 72.6480) ~67 km
    dist = calculate_haversine_distance_km(21.7142, 72.5824, 21.1120, 72.6480)
    assert 60.0 < dist < 75.0

    # Identical coordinates yield 0.0 km
    dist_zero = calculate_haversine_distance_km(21.7142, 72.5824, 21.7142, 72.5824)
    assert dist_zero == 0.0


def test_confidence_encoding():
    """Verifies encoding of confidence levels into ordinal numbers."""
    assert encode_confidence("low") == 0
    assert encode_confidence("nominal") == 1
    assert encode_confidence("high") == 2
    assert encode_confidence("h") == 2
    # Numeric percentage format
    assert encode_confidence(25) == 0
    assert encode_confidence(65) == 1
    assert encode_confidence(95) == 2


def test_daynight_encoding():
    """Verifies encoding of solar illumination regime."""
    assert encode_daynight("D") == 0
    assert encode_daynight("d") == 0
    assert encode_daynight("N") == 1
    assert encode_daynight("n") == 1


def test_radiance_extraction():
    """Verifies radiance extraction and temperature differential calculation."""
    rad = extract_radiance_features(frp=114.6, bright_ti4=368.4, bright_t31=304.2)
    assert rad["frp"] == pytest.approx(114.6)
    assert rad["bright_ti4"] == pytest.approx(368.4)
    assert rad["bright_t31"] == pytest.approx(304.2)
    assert rad["bright_differential"] == pytest.approx(64.2)

    # Missing T31 channel produces None for differential without error
    rad_single = extract_radiance_features(frp=45.0, bright_ti4=340.0, bright_t31=None)
    assert rad_single["bright_t31"] is None
    assert rad_single["bright_differential"] is None


def test_facility_proximity():
    """Verifies spatial proximity and on-site boundary evaluation."""
    facilities = [
        {"id": "FAC_A", "name": "Refinery Alpha", "latitude": 21.7140, "longitude": 72.5820},
        {"id": "FAC_B", "name": "Chemical Beta", "latitude": 22.3500, "longitude": 69.8600}
    ]

    # Hotspot located 150m from Refinery Alpha
    prox_close = calculate_facility_proximity_features(21.7150, 72.5830, facilities)
    assert prox_close["facility_distance_km"] < 0.5
    assert prox_close["is_within_facility"] == 1
    assert prox_close["nearest_facility_id"] == "FAC_A"

    # Hotspot located far away
    prox_far = calculate_facility_proximity_features(25.0000, 75.0000, facilities)
    assert prox_far["facility_distance_km"] > 10.0
    assert prox_far["is_within_facility"] == 0


def test_persistence_and_baseline_deviation():
    """Verifies temporal persistence and baseline surge multiple calculation."""
    pers = calculate_persistence_features(persistence_7d=5, persistence_30d=18, night_ratio=0.8)
    assert pers["persistence_7d"] == 5
    assert pers["persistence_30d"] == 18
    assert pers["night_ratio"] == 0.8

    # Deviation from historical mean: 48 / 12 = 4.0x
    dev = calculate_baseline_deviation_feature(current_count=48, historical_mean=12)
    assert dev == pytest.approx(4.0)

    # Zero historical baseline uses epsilon guard without division by zero
    dev_zero = calculate_baseline_deviation_feature(current_count=5, historical_mean=0)
    assert dev_zero > 100.0


# ----------------------------------------------------------------------------
# 2. SCHEMA VALIDATION & PHYSICAL BOUNDS
# ----------------------------------------------------------------------------

def test_invalid_coordinates_rejected():
    """Verifies that invalid latitude and longitude raise FeatureValidationError."""
    with pytest.raises(FeatureValidationError):
        validate_feature_dict({"latitude": 95.0, "longitude": 72.0})

    with pytest.raises(FeatureValidationError):
        validate_feature_dict({"latitude": 21.0, "longitude": -195.0})


def test_invalid_frp_and_brightness_rejected():
    """Verifies that negative FRP or implausible brightness raises FeatureValidationError."""
    with pytest.raises(FeatureValidationError):
        validate_feature_dict({"frp": -5.0})

    with pytest.raises(FeatureValidationError):
        validate_feature_dict({"bright_ti4": 150.0})  # 150K is below Earth surface thermal limit


# ----------------------------------------------------------------------------
# 3. TARGET LEAKAGE ENFORCEMENT
# ----------------------------------------------------------------------------

def test_target_leakage_detection():
    """Verifies that forbidden downstream columns immediately trigger TargetLeakageError."""
    # Test each forbidden column
    for col in FORBIDDEN_LEAKAGE_COLUMNS:
        with pytest.raises(TargetLeakageError):
            check_for_target_leakage(["frp", "bright_ti4", col])

    # Clean feature list passes
    clean_cols = ["frp", "bright_ti4", "facility_distance_km", "persistence_7d"]
    check_for_target_leakage(clean_cols)


# ----------------------------------------------------------------------------
# 4. DATASET SPLITTERS & PROVENANCE FILTERING
# ----------------------------------------------------------------------------

def test_grouped_spatial_splitter():
    """Verifies that grouped spatial splitting guarantees zero facility leakage across partitions."""
    records = []
    # Create 6 records across 3 facilities
    for i in range(12):
        fac_id = f"FAC_{i % 4}"
        records.append(
            MLRecord(
                event_id=f"evt_{i}",
                source="VIIRS",
                source_event_id=f"src_{i}",
                features={"frp": 25.0},
                label="GAS_FLARE",
                split_group=fac_id
            )
        )

    splitter = GroupedSpatialSplitter(train_ratio=0.5, val_ratio=0.25, seed=42)
    train, val, test = splitter.split(records)

    train_groups = {r.split_group for r in train}
    val_groups = {r.split_group for r in val}
    test_groups = {r.split_group for r in test}

    assert not (train_groups & val_groups), "Train and Val share groups!"
    assert not (train_groups & test_groups), "Train and Test share groups!"
    assert not (val_groups & test_groups), "Val and Test share groups!"
    assert len(train) + len(val) + len(test) == len(records)


def test_temporal_splitter():
    """Verifies that temporal splitting partitions strictly by chronological order."""
    records = [
        MLRecord(event_id="e1", source="V", source_event_id="s1", features={}, acq_datetime=datetime(2026, 8, 1, tzinfo=timezone.utc)),
        MLRecord(event_id="e2", source="V", source_event_id="s2", features={}, acq_datetime=datetime(2026, 8, 15, tzinfo=timezone.utc)),
        MLRecord(event_id="e3", source="V", source_event_id="s3", features={}, acq_datetime=datetime(2026, 9, 1, tzinfo=timezone.utc)),
        MLRecord(event_id="e4", source="V", source_event_id="s4", features={}, acq_datetime=datetime(2026, 9, 15, tzinfo=timezone.utc)),
    ]

    splitter = TemporalSplitter(train_ratio=0.5, val_ratio=0.25)
    train, val, test = splitter.split(records)

    assert len(train) == 2
    assert train[0].event_id == "e1"
    assert train[1].event_id == "e2"
    assert test[-1].event_id == "e4"


def test_synthetic_label_filtering():
    """Verifies that synthetic labels are strictly quarantined from valid training datasets."""
    records = [
        MLRecord(event_id="e1", source="V", source_event_id="s1", features={}, label="GAS_FLARE", label_source="DEMO_SYNTHETIC"),
        MLRecord(event_id="e2", source="V", source_event_id="s2", features={}, label="GAS_FLARE", label_source="VNF_REFERENCE"),
        MLRecord(event_id="e3", source="V", source_event_id="s3", features={}, label=None, label_source="UNLABELED"),
    ]

    # Disallow synthetic (default production policy)
    valid_records = filter_valid_training_records(records, allow_synthetic=False)
    assert len(valid_records) == 1
    assert valid_records[0].event_id == "e2"
    assert valid_records[0].label_source == "VNF_REFERENCE"

    # Allow synthetic (testing mode only)
    all_labeled = filter_valid_training_records(records, allow_synthetic=True)
    assert len(all_labeled) == 2


# ----------------------------------------------------------------------------
# 5. HARD RULE: LABEL_RULE_COLUMNS & VERIFIED_LABELS ENFORCEMENT
# ----------------------------------------------------------------------------

def test_label_rule_columns_cannot_be_model_inputs():
    """
    Hard rule: columns in features.LABEL_RULE_COLUMNS must never be used as model inputs.
    Verifies that every column in LABEL_RULE_COLUMNS raises TargetLeakageError.
    """
    assert len(LABEL_RULE_COLUMNS) > 0, "LABEL_RULE_COLUMNS must not be empty"

    for col in LABEL_RULE_COLUMNS:
        with pytest.raises(TargetLeakageError):
            check_for_target_leakage(["frp", "bright_ti4", col])

        with pytest.raises(TargetLeakageError):
            validate_feature_dict({"frp": 10.0, "latitude": 21.5, "longitude": 72.5, col: "leak"})


def test_model_accuracy_strictly_on_verified_labels():
    """
    Hard rule: Model accuracy is reported only on verified labels, never on weak labels.
    Verifies that evaluation guards reject WEAK_LABEL and DEMO_SYNTHETIC data.
    """
    import pandas as pd

    # Weak labels must raise ValueError during evaluation
    df_weak = pd.DataFrame([
        {"label_type": "WEAK_LABEL", "label": "AGRICULTURAL_BURNING"},
        {"label_type": "REFERENCE_LABEL", "label": "GAS_FLARE"},
    ])
    with pytest.raises(ValueError, match="Model accuracy must NEVER be reported on weak labels"):
        assert_verified_labels_only(df_weak)

    # Synthetic demo labels must raise ValueError
    df_synthetic = pd.DataFrame([
        {"label_type": "DEMO_SYNTHETIC", "label": "GAS_FLARE"},
    ])
    with pytest.raises(ValueError, match="Model accuracy must NEVER be reported on synthetic demo labels"):
        assert_verified_labels_only(df_synthetic)

    # Clean verified labels (DIRECT_GROUND_TRUTH, REFERENCE_LABEL) pass audit
    df_verified = pd.DataFrame([
        {"label_type": "DIRECT_GROUND_TRUTH", "label": "INDUSTRIAL_FIRE"},
        {"label_type": "REFERENCE_LABEL", "label": "GAS_FLARE"},
    ])
    assert_verified_labels_only(df_verified)

