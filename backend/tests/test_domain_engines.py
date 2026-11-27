"""
AgniSense AI — Python Domain Engine Deterministic Tests
Verifies that backend/app/services/anomaly_engine.py and backend/app/services/risk_engine.py
match 100% of the TypeScript specifications from src/lib/__tests__/verifyEngines.ts:
Cases A through J, mathematical properties, edge cases, boundary conditions, and invariant guarantees.
"""

import pytest
import math
from app.services.anomaly_engine import (
    calculate_facility_baseline,
    calculate_event_anomaly,
    evaluate_event_anomaly_from_baseline,
    ANOMALY_THRESHOLDS,
    EPSILON
)
from app.services.risk_engine import (
    calculate_deterministic_risk,
    calculate_event_risk,
    get_risk_level_from_score,
    normalize_frp,
    normalize_baseline_deviation,
    normalize_facility_proximity,
    normalize_persistence,
    normalize_confidence,
    RISK_WEIGHTS,
    RISK_LEVEL_BOUNDARIES
)


# ============================================================================
# 1. ANOMALY ENGINE TESTS (Cases A, B, C, H, I, I2, G)
# ============================================================================

def test_case_a_normal_facility_baseline():
    """Case A: Normal facility (1.0x baseline)."""
    history = [12, 12, 12, 12]
    current_rate = 12
    res = calculate_facility_baseline(history, current_rate)
    assert res["baseline_mean"] == 12
    assert res["deviation_multiple"] == 1.0
    assert res["status"] == "NORMAL"
    assert res["is_anomaly"] is False


def test_case_b_elevated_anomalous_threshold():
    """Case B: 2x baseline (Elevated/Anomalous threshold)."""
    history = [10, 10, 10]
    current_rate = 20
    res = calculate_facility_baseline(history, current_rate)
    assert res["baseline_mean"] == 10
    assert res["deviation_multiple"] == 2.0
    assert res["status"] == "ANOMALOUS"
    assert res["is_anomaly"] is True


def test_case_c_critical_anomaly_threshold():
    """Case C: 3.5x baseline (Critical anomaly threshold)."""
    history = [12, 14, 11, 13]
    current_rate = 45  # ~3.6x
    res = calculate_facility_baseline(history, current_rate)
    assert res["deviation_multiple"] >= 3.0
    assert res["status"] == "CRITICAL_ANOMALY"
    assert res["is_anomaly"] is True
    assert res["z_score"] is not None and res["z_score"] > 5


def test_case_h_zero_baseline():
    """Case H: Zero baseline (0 historical detections)."""
    history = [0, 0, 0]
    current_rate = 5
    res = calculate_facility_baseline(history, current_rate)
    assert res["baseline_mean"] == 0
    assert not math.isnan(res["deviation_multiple"])
    assert res["status"] == "CRITICAL_ANOMALY"
    assert res["is_anomaly"] is True


def test_case_i_single_historical_observation():
    """Case I: Single historical observation (N=1 std handling)."""
    history = [15]
    current_rate = 18
    res = calculate_facility_baseline(history, current_rate)
    assert res["baseline_mean"] == 15
    assert res["baseline_std"] == 0
    assert res["z_score"] is None
    assert res["status"] == "NORMAL"


def test_case_i2_empty_historical_data_handling():
    """Case I2: Empty historical data handling."""
    history = []
    current_rate = 10
    res = calculate_facility_baseline(history, current_rate)
    assert res["status"] == "NO_BASELINE"
    assert res["is_anomaly"] is False
    assert res["z_score"] is None


def test_case_g_event_with_no_associated_facility_baseline():
    """Case G: Event with no associated facility baseline."""
    event = {"id": "evt_orphan_999"}
    res = calculate_event_anomaly(event, None)
    assert res["status"] == "NO_BASELINE"
    assert res["is_anomaly"] is False
    assert res["facility_baseline"] is None


def test_evaluate_event_anomaly_from_baseline_thresholds():
    """Verify threshold evaluation helper directly."""
    assert evaluate_event_anomaly_from_baseline(1.2)["status"] == "NORMAL"
    assert evaluate_event_anomaly_from_baseline(1.8)["status"] == "ELEVATED"
    assert evaluate_event_anomaly_from_baseline(2.5)["status"] == "ANOMALOUS"
    assert evaluate_event_anomaly_from_baseline(3.5)["status"] == "CRITICAL_ANOMALY"
    assert evaluate_event_anomaly_from_baseline(None)["status"] == "UNASSOCIATED"


# ============================================================================
# 2. RISK ENGINE TESTS (Cases D, E, F, J, Invariants)
# ============================================================================

def test_case_d_very_high_frp_clamp():
    """Case D: Very high FRP (>150 MW clamp)."""
    norm_high = normalize_frp(250)
    assert norm_high == 1.0

    assessment = calculate_deterministic_risk(
        frp=180,
        baseline_deviation=4.5,
        facility_distance_km=0.05,
        persistence_7d=7,
        classification_confidence=0.95
    )
    assert assessment["risk_score"] <= 100
    assert assessment["risk_score"] >= 95
    assert assessment["risk_level"] == "CRITICAL"


def test_case_e_distant_event():
    """Case E: Distant event (>5.0 km)."""
    norm_dist = normalize_facility_proximity(6.2)
    assert norm_dist == 0.0

    assessment = calculate_deterministic_risk(
        frp=25,
        baseline_deviation=1.0,
        facility_distance_km=8.5,
        persistence_7d=1,
        classification_confidence=0.7
    )
    assert assessment["risk_level"] == "LOW"
    assert assessment["risk_score"] <= 30


def test_case_f_high_classification_confidence():
    """Case F: High classification confidence (1.0)."""
    assert normalize_confidence(1.0) == 1.0


def test_case_j_missing_optional_features_renormalization():
    """Case J: Missing optional features (renormalization)."""
    assessment = calculate_deterministic_risk(
        frp=120,
        baseline_deviation=None,
        facility_distance_km=None,
        persistence_7d=6,
        classification_confidence=0.9
    )
    effective_sum = sum(f["effective_weight"] for f in assessment["contributions"])
    assert abs(effective_sum - 1.0) < 0.01
    assert len(assessment["contributions"]) == 3
    assert 80 <= assessment["risk_score"] <= 100


def test_invariant_risk_score_bounds():
    """Invariant: Risk score always within [0, 100]."""
    max_risk = calculate_deterministic_risk(
        frp=9999,
        baseline_deviation=99,
        facility_distance_km=0,
        persistence_7d=99,
        classification_confidence=1.0
    )
    assert max_risk["risk_score"] == 100

    min_risk = calculate_deterministic_risk(
        frp=0,
        baseline_deviation=0.1,
        facility_distance_km=999,
        persistence_7d=0,
        classification_confidence=0
    )
    assert min_risk["risk_score"] == 0


def test_invariant_risk_level_boundaries():
    """Invariant: Risk level boundaries."""
    assert get_risk_level_from_score(0) == "LOW"
    assert get_risk_level_from_score(30) == "LOW"
    assert get_risk_level_from_score(31) == "MODERATE"
    assert get_risk_level_from_score(60) == "MODERATE"
    assert get_risk_level_from_score(61) == "HIGH"
    assert get_risk_level_from_score(80) == "HIGH"
    assert get_risk_level_from_score(81) == "CRITICAL"
    assert get_risk_level_from_score(100) == "CRITICAL"
