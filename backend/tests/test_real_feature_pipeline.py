"""
AgniSense AI — Phase 6 Real Feature Construction & Inference Test Suite
Validates all 25 required criteria from Phase 6 specification:
1. Exact 15-feature schema
2. Exact feature ordering
3. FIRMS feature extraction
4. bright_differential handling (none if either missing, never 0.0)
5. Confidence encoding (0=low, 1=nominal, 2=high)
6. Day/night encoding (0=Day, 1=Night)
7. Facility distance calculation
8. Facility containment (<= 0.5km threshold)
9. Temporal persistence calculation
10. Strict no-lookahead guard (t < T)
11. Night ratio calculation
12. Baseline deviation calculation
13. Missing WorldCover handling (none if unintegrated)
14. Missing brightness values handling
15. No fabricated defaults rejection
16. Target leakage rejection
17. Feature provenance completeness
18. Real event lookup
19. Binary inference execution
20. Multiclass inference execution
21. TreeSHAP generation & additivity
22. Deterministic risk engine separation
23. Anomaly engine calculation
24. Complete event analysis pipeline
25. Demo/Real mode separation
"""

import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.ml.feature_builder import FeatureBuilder, APPROVED_FEATURE_COLUMNS
from app.ml.event_analyzer import get_real_event_analyzer, CERTIFIED_FACILITY_CATALOG
from app.ml.feature_schema import TargetLeakageError


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def base_real_event():
    return {
        "id": "real_firms_test_001",
        "source": "NASA_FIRMS_VIIRS",
        "source_event_id": "FIRMS_N20_20260210_T1422",
        "latitude": 21.7142,
        "longitude": 72.5824,
        "acq_datetime": datetime(2026, 2, 10, 14, 22, 0, tzinfo=timezone.utc),
        "satellite": "NOAA-20",
        "instrument": "VIIRS",
        "confidence": "high",
        "bright_ti4": 368.4,
        "bright_t31": 304.2,
        "frp": 114.6,
        "daynight": "N"
    }


# ============================================================================
# 1. Exact 15-feature schema
# ============================================================================
def test_01_exact_15_feature_schema(base_real_event):
    vector, feature_dict, provenance = FeatureBuilder.build(
        base_real_event,
        facility_catalog=CERTIFIED_FACILITY_CATALOG
    )
    assert len(feature_dict) == 15
    assert len(vector.to_ordered_list()) == 15
    assert len(APPROVED_FEATURE_COLUMNS) == 15


# ============================================================================
# 2. Exact feature ordering
# ============================================================================
def test_02_exact_feature_ordering(base_real_event):
    vector, feature_dict, _ = FeatureBuilder.build(
        base_real_event,
        facility_catalog=CERTIFIED_FACILITY_CATALOG
    )
    ordered_keys = list(feature_dict.keys())
    assert ordered_keys == APPROVED_FEATURE_COLUMNS
    assert ordered_keys[0] == "latitude"
    assert ordered_keys[1] == "longitude"
    assert ordered_keys[2] == "frp"
    assert ordered_keys[3] == "bright_ti4"
    assert ordered_keys[4] == "bright_t31"
    assert ordered_keys[5] == "bright_differential"
    assert ordered_keys[6] == "confidence_encoded"
    assert ordered_keys[7] == "daynight_encoded"
    assert ordered_keys[8] == "facility_distance_km"
    assert ordered_keys[9] == "is_within_facility"
    assert ordered_keys[10] == "persistence_7d"
    assert ordered_keys[11] == "persistence_30d"
    assert ordered_keys[12] == "night_ratio"
    assert ordered_keys[13] == "baseline_deviation"
    assert ordered_keys[14] == "land_cover_code"


# ============================================================================
# 3. FIRMS feature extraction
# ============================================================================
def test_03_firms_feature_extraction(base_real_event):
    _, feature_dict, _ = FeatureBuilder.build(
        base_real_event,
        facility_catalog=CERTIFIED_FACILITY_CATALOG
    )
    assert feature_dict["latitude"] == pytest.approx(21.7142)
    assert feature_dict["longitude"] == pytest.approx(72.5824)
    assert feature_dict["frp"] == pytest.approx(114.6)
    assert feature_dict["bright_ti4"] == pytest.approx(368.4)
    assert feature_dict["bright_t31"] == pytest.approx(304.2)


# ============================================================================
# 4. bright_differential handling (none if either missing, never 0.0)
# ============================================================================
def test_04_bright_differential_calculation_and_null_handling(base_real_event):
    # Case A: both present
    _, feat_both, prov_both = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feat_both["bright_differential"] == pytest.approx(64.2)

    # Case B: bright_t31 missing
    event_no_t31 = dict(base_real_event)
    event_no_t31["bright_t31"] = None
    _, feat_no_t31, prov_no_t31 = FeatureBuilder.build(event_no_t31, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feat_no_t31["bright_differential"] is None
    diff_prov = next(p for p in prov_no_t31 if p.feature == "bright_differential")
    assert diff_prov.available is False
    assert diff_prov.provenance_type == "UNAVAILABLE"


# ============================================================================
# 5. Confidence encoding (0=low, 1=nominal, 2=high)
# ============================================================================
def test_05_confidence_encoding(base_real_event):
    for conf_str, expected in [("low", 0), ("nominal", 1), ("high", 2), ("h", 2), ("l", 0)]:
        ev = dict(base_real_event, confidence=conf_str)
        _, feats, _ = FeatureBuilder.build(ev, facility_catalog=CERTIFIED_FACILITY_CATALOG)
        assert feats["confidence_encoded"] == expected


# ============================================================================
# 6. Day/night encoding (0=Day, 1=Night)
# ============================================================================
def test_06_daynight_encoding(base_real_event):
    ev_night = dict(base_real_event, daynight="N")
    _, feats_n, _ = FeatureBuilder.build(ev_night, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats_n["daynight_encoded"] == 1

    ev_day = dict(base_real_event, daynight="D")
    _, feats_d, _ = FeatureBuilder.build(ev_day, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats_d["daynight_encoded"] == 0


# ============================================================================
# 7. Facility distance calculation
# ============================================================================
def test_07_facility_distance_calculation(base_real_event):
    # Event coordinate matches FAC_NARMADA exactly (21.7142, 72.5824)
    _, feats, prov = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats["facility_distance_km"] == pytest.approx(0.0, abs=0.01)
    dist_prov = next(p for p in prov if p.feature == "facility_distance_km")
    assert dist_prov.provenance_type == "POSTGIS_SPATIAL"


# ============================================================================
# 8. Facility containment (<= 0.5km threshold)
# ============================================================================
def test_08_facility_containment(base_real_event):
    # Inside facility (0 km)
    _, feats_inside, _ = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats_inside["is_within_facility"] == 1

    # Distant coordinate (100km away)
    distant_ev = dict(base_real_event, latitude=20.0, longitude=75.0)
    _, feats_distant, _ = FeatureBuilder.build(distant_ev, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats_distant["is_within_facility"] == 0
    assert feats_distant["facility_distance_km"] > 50.0


# ============================================================================
# 9. Temporal persistence calculation
# ============================================================================
def test_09_temporal_persistence_calculation(base_real_event):
    t = base_real_event["acq_datetime"]
    history = [
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=2), "daynight": "N"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=5), "daynight": "N"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=15), "daynight": "N"},
    ]
    _, feats, _ = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG, historical_events=history)
    assert feats["persistence_7d"] == 2
    assert feats["persistence_30d"] == 3


# ============================================================================
# 10. Strict no-lookahead guard (t < T)
# ============================================================================
def test_10_strict_no_lookahead_guard(base_real_event):
    t = base_real_event["acq_datetime"]
    # Provide events occurring at t, after t, and before t
    history = [
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=1), "daynight": "N"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t, "daynight": "N"},  # EXACT T: MUST BE EXCLUDED
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t + timedelta(days=1), "daynight": "N"}, # FUTURE: MUST BE EXCLUDED
    ]
    _, feats, _ = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG, historical_events=history)
    # Only the 1 event strictly before t must be counted
    assert feats["persistence_7d"] == 1
    assert feats["persistence_30d"] == 1


# ============================================================================
# 11. Night ratio calculation
# ============================================================================
def test_11_night_ratio_calculation(base_real_event):
    t = base_real_event["acq_datetime"]
    history = [
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=2), "daynight": "N"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=3), "daynight": "D"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=4), "daynight": "N"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=5), "daynight": "D"},
    ]
    _, feats, _ = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG, historical_events=history)
    assert feats["night_ratio"] == pytest.approx(0.5)


# ============================================================================
# 12. Baseline deviation calculation
# ============================================================================
def test_12_baseline_deviation_calculation(base_real_event):
    t = base_real_event["acq_datetime"]
    # FRP = 114.6; Historical observations mean = (50 + 50) / 2 = 50.0 -> ratio = 114.6 / 50 = 2.29x
    history = [
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=2), "frp": 50.0, "facility_id": "FAC_NARMADA"},
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=5), "frp": 50.0, "facility_id": "FAC_NARMADA"},
    ]
    _, feats, _ = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG, historical_events=history)
    assert feats["baseline_deviation"] == pytest.approx(2.29, abs=0.02)


# ============================================================================
# 13. Missing WorldCover handling (none if unintegrated)
# ============================================================================
def test_13_missing_worldcover_handling(base_real_event):
    _, feats, prov = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats["land_cover_code"] is None
    wc_prov = next(p for p in prov if p.feature == "land_cover_code")
    assert wc_prov.available is False
    assert wc_prov.provenance_type == "UNAVAILABLE"


# ============================================================================
# 14. Missing brightness values handling
# ============================================================================
def test_14_missing_brightness_values_handling(base_real_event):
    ev = dict(base_real_event, bright_t31=None)
    vector, feats, prov = FeatureBuilder.build(ev, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert feats["bright_t31"] is None
    assert feats["bright_differential"] is None
    assert vector.bright_t31 is None
    assert vector.bright_differential is None


# ============================================================================
# 15. No fabricated defaults rejection
# ============================================================================
def test_15_no_fabricated_defaults_when_facilities_empty(base_real_event):
    # Empty facility catalog -> facility_distance_km MUST NOT be fabricated to 0, 1, 5, 10, or 100
    _, feats, prov = FeatureBuilder.build(base_real_event, facility_catalog=[])
    assert feats["facility_distance_km"] is None
    assert feats["is_within_facility"] is None
    fac_prov = next(p for p in prov if p.feature == "facility_distance_km")
    assert fac_prov.available is False
    assert fac_prov.provenance_type == "UNAVAILABLE"


# ============================================================================
# 16. Target leakage rejection
# ============================================================================
def test_16_target_leakage_rejection(base_real_event):
    for leakage_key in ["risk_score", "classification", "is_anomaly", "predicted_class", "label"]:
        contaminated = dict(base_real_event)
        contaminated[leakage_key] = "LEAKED_VALUE"
        with pytest.raises(TargetLeakageError):
            FeatureBuilder.build(contaminated, facility_catalog=CERTIFIED_FACILITY_CATALOG)


# ============================================================================
# 17. Feature provenance completeness
# ============================================================================
def test_17_feature_provenance_completeness(base_real_event):
    _, _, prov = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    assert len(prov) == 15
    provenance_features = [p.feature for p in prov]
    assert provenance_features == APPROVED_FEATURE_COLUMNS

    valid_tiers = {
        "DIRECT_SOURCE",
        "DERIVED_FROM_SOURCE",
        "POSTGIS_SPATIAL",
        "HISTORICAL_TEMPORAL",
        "WORLDCOVER",
        "UNAVAILABLE"
    }
    for p in prov:
        assert p.provenance_type in valid_tiers
        assert isinstance(p.available, bool)


# ============================================================================
# 18. Real event lookup
# ============================================================================
def test_18_real_event_lookup():
    analyzer = get_real_event_analyzer()
    # Certified event from dataset_all.csv
    event = analyzer.load_thermal_event("FIRMS_N_5e488146ec3d1e4a74ca")
    assert event is not None
    assert event["latitude"] > 0
    assert event["longitude"] > 0
    assert event["frp"] > 0


# ============================================================================
# 19. Binary inference execution
# ============================================================================
def test_19_binary_inference_execution():
    analyzer = get_real_event_analyzer()
    res = analyzer.analyze_event("FIRMS_N_5e488146ec3d1e4a74ca", model_type="binary")
    assert res["classification"]["model"] == "xgboost_binary"
    assert res["classification"]["predicted_class"] in ("GAS_FLARE", "NON_FLARE")
    assert 0.0 <= res["classification"]["probability"] <= 1.0


# ============================================================================
# 20. Multiclass inference execution
# ============================================================================
def test_20_multiclass_inference_execution():
    analyzer = get_real_event_analyzer()
    res = analyzer.analyze_event("FIRMS_N_5e488146ec3d1e4a74ca", model_type="multiclass")
    assert res["classification"]["model"] == "xgboost_multiclass"
    assert res["classification"]["predicted_class"] in ("GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE")
    probs = res["classification"]["probabilities"]
    assert sum(probs.values()) == pytest.approx(1.0, abs=0.01)


# ============================================================================
# 21. TreeSHAP generation & additivity
# ============================================================================
def test_21_treeshap_generation_and_additivity():
    analyzer = get_real_event_analyzer()
    res = analyzer.analyze_event("FIRMS_N_5e488146ec3d1e4a74ca", model_type="multiclass")
    expl = res["explanation"]
    assert expl["method"] == "TreeSHAP"
    assert expl["additivity_verified"] is True
    assert len(expl["top_positive_features"]) > 0


# ============================================================================
# 22. Deterministic risk engine separation
# ============================================================================
def test_22_deterministic_risk_engine_separation():
    analyzer = get_real_event_analyzer()
    res = analyzer.analyze_event("FIRMS_N_5e488146ec3d1e4a74ca")
    risk = res["risk"]
    assert risk["method"] == "deterministic_risk_engine"
    assert 0 <= risk["score"] <= 100
    assert risk["level"] in ("LOW", "MODERATE", "HIGH", "CRITICAL")
    assert "contributions" in risk


# ============================================================================
# 23. Anomaly engine calculation
# ============================================================================
def test_23_anomaly_engine_calculation():
    analyzer = get_real_event_analyzer()
    res = analyzer.analyze_event("FIRMS_N_5e488146ec3d1e4a74ca")
    anomaly = res["anomaly"]
    assert anomaly["method"] == "historical_baseline"
    assert anomaly["status"] in ("NORMAL", "ELEVATED", "ANOMALOUS", "CRITICAL_ANOMALY", "UNASSOCIATED")
    assert isinstance(anomaly["is_anomaly"], bool)


# ============================================================================
# 24. Complete event analysis pipeline via FastAPI endpoint
# ============================================================================
def test_24_complete_event_analysis_api_endpoint(client):
    resp = client.post("/api/v1/ml/events/FIRMS_N_5e488146ec3d1e4a74ca/analyze?model_type=multiclass")
    assert resp.status_code == 200
    data = resp.json()

    assert data["data_mode"] == "REAL"
    assert data["model_status"] == "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    assert data["event"]["event_id"] == "FIRMS_N_5e488146ec3d1e4a74ca"
    assert len(data["features"]["values"]) == 15
    assert len(data["features"]["provenance"]) == 15
    assert data["classification"]["model"] == "xgboost_multiclass"
    assert data["explanation"]["additivity_verified"] is True
    assert 0 <= data["risk"]["score"] <= 100


# ============================================================================
# 25. Demo vs Real mode separation
# ============================================================================
def test_25_demo_vs_real_mode_separation(client):
    # If client requests a non-existent or synthetic demo event ID in the REAL endpoint:
    # Endpoint must return 404 and NOT silently substitute fake values
    resp = client.post("/api/v1/ml/events/evt_non_existent_fake_id/analyze")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


# ============================================================================
# 26. Semantic safety: proximity threshold documentation & baseline metadata
# ============================================================================
def test_26_semantic_safety_proximity_and_baseline_metadata(client, base_real_event):
    # 1. Verify is_within_facility schema description and provenance documentation
    _, feats, prov = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG)
    fac_prov = next(p for p in prov if p.feature == "is_within_facility")
    assert "0.5 km" in fac_prov.note
    assert "Does NOT represent geometric polygon containment" in fac_prov.note

    # 2. Verify baseline_deviation metadata when no historical baseline exists
    base_prov_no_hist = next(p for p in prov if p.feature == "baseline_deviation")
    assert base_prov_no_hist.available is False
    assert "INSUFFICIENT_HISTORY" in base_prov_no_hist.note

    # 3. Verify baseline_deviation metadata when historical baseline exists
    t = base_real_event["acq_datetime"]
    history = [
        {"latitude": 21.7142, "longitude": 72.5824, "acq_datetime": t - timedelta(days=2), "frp": 50.0, "facility_id": "FAC_NARMADA"},
    ]
    _, _, prov_hist = FeatureBuilder.build(base_real_event, facility_catalog=CERTIFIED_FACILITY_CATALOG, historical_events=history)
    base_prov_hist = next(p for p in prov_hist if p.feature == "baseline_deviation")
    assert base_prov_hist.available is True
    assert "FRP / facility baseline mean" in base_prov_hist.note

    # 4. Verify API response anomaly assessment metadata
    resp = client.post("/api/v1/ml/events/FIRMS_N_5e488146ec3d1e4a74ca/analyze?model_type=multiclass")
    assert resp.status_code == 200
    anomaly = resp.json()["anomaly"]
    assert "baseline_available" in anomaly
    assert "baseline_status" in anomaly
    assert isinstance(anomaly["baseline_available"], bool)
    assert anomaly["baseline_status"] in ("AVAILABLE", "INSUFFICIENT_HISTORY", "UNASSOCIATED")

