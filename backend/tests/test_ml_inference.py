"""
Phase 4D Unit & Integration Tests: FastAPI ML Inference Endpoints, SHAP, Risk, and Anomaly Engines.
"""

import os
import json
import pytest
from fastapi.testclient import TestClient
import pandas as pd

from app.main import app
from app.ml.model import APPROVED_FEATURE_COLUMNS


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_feature_payload():
    """Valid feature vector extracted from certified historical observation."""
    return {
        "latitude": 21.7082,
        "longitude": 72.5892,
        "frp": 185.0,
        "bright_ti4": 382.4,
        "bright_t31": 318.5,
        "bright_differential": 63.9,
        "confidence_encoded": 2,
        "daynight_encoded": 0,
        "facility_distance_km": 1.04,
        "is_within_facility": 0,
        "persistence_7d": 0,
        "persistence_30d": 0,
        "night_ratio": 0.0,
        "baseline_deviation": 1.0,
        "land_cover_code": 0
    }


def test_ml_health_endpoint(client):
    """Verify /api/v1/ml/health returns loaded status and library versions."""
    res = client.get("/api/v1/ml/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["binary_model"] == "loaded"
    assert data["multiclass_model"] == "loaded"
    assert data["feature_count"] == 15
    assert data["model_status"] == "PRELIMINARY RESEARCH / HACKATHON PROTOTYPE"
    assert "xgboost_version" in data
    assert "shap_version" in data


def test_predict_binary_valid(client, sample_feature_payload):
    """Verify POST /api/v1/ml/predict/binary returns valid prediction and probability distribution."""
    res = client.post("/api/v1/ml/predict/binary", json={"features": sample_feature_payload})
    assert res.status_code == 200
    data = res.json()

    assert data["data_mode"] == "REAL_INFERENCE"
    pred = data["prediction"]
    assert pred["predicted_class"] in ["NON_FLARE", "GAS_FLARE"]
    assert 0.0 <= pred["probability"] <= 1.0
    assert "NON_FLARE" in pred["probabilities"]
    assert "GAS_FLARE" in pred["probabilities"]
    # Probabilities sum to 1.0
    assert abs(sum(pred["probabilities"].values()) - 1.0) < 1e-4


def test_predict_multiclass_valid(client, sample_feature_payload):
    """Verify POST /api/v1/ml/predict/multiclass returns 4 classes and sum to ~1.0."""
    res = client.post("/api/v1/ml/predict/multiclass", json={"features": sample_feature_payload})
    assert res.status_code == 200
    data = res.json()

    assert data["data_mode"] == "REAL_INFERENCE"
    pred = data["prediction"]
    assert pred["predicted_class"] in ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]
    assert 0.0 <= pred["probability"] <= 1.0

    probs = pred["probabilities"]
    assert set(probs.keys()) == {"GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"}
    assert abs(sum(probs.values()) - 1.0) < 1e-4


def test_explain_endpoint_binary_and_multiclass(client, sample_feature_payload):
    """Verify POST /api/v1/ml/explain returns verified TreeSHAP attributions."""
    # 1. Binary Explanation
    res_bin = client.post("/api/v1/ml/explain", json={
        "model_type": "binary",
        "event_id": "test_event_001",
        "features": sample_feature_payload
    })
    assert res_bin.status_code == 200
    data_bin = res_bin.json()
    assert data_bin["additivity_verified"] is True
    assert data_bin["model_type"] == "binary_xgboost"
    assert "top_positive_features" in data_bin
    assert "top_negative_features" in data_bin
    assert "XGBoost Classification Contribution" in data_bin["explanation_scope"]

    # 2. Multiclass Explanation
    res_mc = client.post("/api/v1/ml/explain", json={
        "model_type": "multiclass",
        "event_id": "test_event_002",
        "features": sample_feature_payload
    })
    assert res_mc.status_code == 200
    data_mc = res_mc.json()
    assert data_mc["additivity_verified"] is True
    assert data_mc["model_type"] == "multiclass_xgboost"
    assert "per_class_shap" in data_mc


def test_analyze_endpoint_combines_separate_concepts(client, sample_feature_payload):
    """Verify POST /api/v1/ml/analyze cleanly separates classification, SHAP, risk, and anomaly."""
    res = client.post("/api/v1/ml/analyze", json={"features": sample_feature_payload})
    assert res.status_code == 200
    data = res.json()

    assert "classification" in data
    assert "explanation" in data
    assert "risk" in data
    assert "anomaly" in data

    # Classification
    assert data["classification"]["model"] == "xgboost_multiclass"
    assert data["classification"]["predicted_class"] in ["GAS_FLARE", "MINING", "WILDFIRE", "INDUSTRIAL_FIRE"]

    # TreeSHAP Explanation
    assert data["explanation"]["method"] == "TreeSHAP"
    assert data["explanation"]["additivity_verified"] is True

    # Risk Engine (0-100 score)
    assert 0 <= data["risk"]["score"] <= 100
    assert data["risk"]["level"] in ["LOW", "MODERATE", "HIGH", "CRITICAL"]
    assert data["risk"]["method"] == "deterministic_risk_engine"

    # Anomaly Engine
    assert data["anomaly"]["method"] == "historical_baseline"
    assert "is_anomaly" in data["anomaly"]

    # Scientific disclaimer
    assert "Classification probability != Risk score" in data["scientific_disclaimer"]


def test_analyze_event_id_lookup(client):
    """Verify POST /api/v1/ml/analyze with certified event_id succeeds, and invalid ID returns 404."""
    # Valid event ID from evaluation dataset
    res_valid = client.post("/api/v1/ml/analyze", json={"event_id": "FIRMS_N_5e488146ec3d1e4a74ca"})
    assert res_valid.status_code == 200
    data = res_valid.json()
    assert data["event"]["event_id"] == "FIRMS_N_5e488146ec3d1e4a74ca"
    assert data["classification"]["predicted_class"] == "INDUSTRIAL_FIRE"

    # Invalid event ID returns 404
    res_invalid = client.post("/api/v1/ml/analyze", json={"event_id": "NON_EXISTENT_HOTSPOT_999"})
    assert res_invalid.status_code == 404
    assert "not found" in res_invalid.json()["detail"].lower()


def test_input_validation_and_leakage_guards(client, sample_feature_payload):
    """Verify input validation rejects missing fields, out-of-bounds numbers, and extra keys."""
    # 1. Missing required field
    bad_payload = dict(sample_feature_payload)
    del bad_payload["frp"]
    res1 = client.post("/api/v1/ml/predict/binary", json={"features": bad_payload})
    assert res1.status_code == 422

    # 2. Out of bounds latitude (> 90.0)
    bad_payload2 = dict(sample_feature_payload)
    bad_payload2["latitude"] = 95.0
    res2 = client.post("/api/v1/ml/predict/binary", json={"features": bad_payload2})
    assert res2.status_code == 422

    # 3. Invalid categorical value (daynight_encoded must be 0 or 1)
    bad_payload3 = dict(sample_feature_payload)
    bad_payload3["daynight_encoded"] = 5
    res3 = client.post("/api/v1/ml/predict/binary", json={"features": bad_payload3})
    assert res3.status_code == 422

    # 4. Extra forbidden keys (ConfigDict(extra="forbid"))
    bad_payload4 = dict(sample_feature_payload)
    bad_payload4["risk_score"] = 85  # Target leakage attempt
    res4 = client.post("/api/v1/ml/predict/binary", json={"features": bad_payload4})
    assert res4.status_code == 422
    assert "extra_forbidden" in str(res4.json())


def test_deterministic_repeated_inference(client, sample_feature_payload):
    """Verify running inference multiple times yields bit-exact identical outputs."""
    res1 = client.post("/api/v1/ml/predict/multiclass", json={"features": sample_feature_payload})
    res2 = client.post("/api/v1/ml/predict/multiclass", json={"features": sample_feature_payload})

    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res1.json() == res2.json()
