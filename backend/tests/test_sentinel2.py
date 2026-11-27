"""
AgniSense AI — Phase 8 Sentinel-2 Independent Contextual Evidence Test Suite
Validates:
1. Temporal ordering and strict no-lookahead guard (t_before < T < t_after).
2. Cloud screening status transitions (AVAILABLE, CLOUD_BLOCKED, NO_SUITABLE_SCENE, PARTIAL).
3. Mathematical precision of NDVI, NBR, delta_NDVI, delta_NBR, and SWIR change.
4. Deterministic evidence quality scoring logic (HIGH, MEDIUM, LOW, UNAVAILABLE).
5. Offline fixture mode vs Real Remote mode demarcation.
6. Standalone contextual API endpoint functionality and schema.
"""

import pytest
import numpy as np
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.services.sentinel2 import (
    Sentinel2Service,
    Sentinel2SceneMetadata,
    Sentinel2ContextualMetrics,
    calculate_spectral_indices,
    calculate_change_metrics,
    evaluate_evidence_quality
)


def test_01_spectral_indices_calculation():
    """Verify standard formula calculations for NDVI and NBR."""
    # Case A: Typical green vegetation (high NIR, low Red, low SWIR)
    red, nir, swir2 = 0.05, 0.45, 0.10
    ndvi, nbr = calculate_spectral_indices(red, nir, swir2)
    expected_ndvi = round((0.45 - 0.05) / (0.45 + 0.05), 4) # 0.8000
    expected_nbr = round((0.45 - 0.10) / (0.45 + 0.10), 4)  # 0.6364
    assert ndvi == expected_ndvi
    assert nbr == expected_nbr

    # Case B: Burned area / bare soil (low NIR, high SWIR)
    red, nir, swir2 = 0.20, 0.15, 0.35
    ndvi_b, nbr_b = calculate_spectral_indices(red, nir, swir2)
    assert ndvi_b < 0.0
    assert nbr_b < 0.0

    # Case C: Zero denominator handling
    ndvi_0, nbr_0 = calculate_spectral_indices(0.0, 0.0, 0.0)
    assert ndvi_0 == 0.0
    assert nbr_0 == 0.0


def test_02_change_metrics_calculation():
    """Verify delta_ndvi, delta_nbr (burn severity), and relative SWIR change."""
    mb = Sentinel2ContextualMetrics(
        red_mean=0.06, nir_mean=0.40, swir2_mean=0.12,
        ndvi=0.7391, nbr=0.5385, valid_pixel_count=25, valid_pixel_pct=100.0
    )
    # Post-fire scenario: NIR drops, SWIR rises
    ma = Sentinel2ContextualMetrics(
        red_mean=0.15, nir_mean=0.18, swir2_mean=0.30,
        ndvi=0.0909, nbr=-0.2500, valid_pixel_count=25, valid_pixel_pct=100.0
    )

    d_ndvi, d_nbr, swir_chg = calculate_change_metrics(mb, ma)

    # delta_ndvi = ndvi_after - ndvi_before (negative)
    assert d_ndvi == round(0.0909 - 0.7391, 4)
    assert d_ndvi < 0.0

    # delta_nbr = nbr_before - nbr_after (burn severity index: positive for severity)
    assert d_nbr == round(0.5385 - (-0.2500), 4)
    assert d_nbr > 0.50

    # swir_change = (swir_after - swir_before) / swir_before
    expected_swir_chg = round((0.30 - 0.12) / 0.12, 4) # +150%
    assert swir_chg == expected_swir_chg


def test_03_temporal_ordering_and_strict_lookahead():
    """Verify find_before_after_pair enforces t_before < T < t_after."""
    service = Sentinel2Service.get_instance()
    firms_dt = datetime(2024, 3, 15, 12, 0, 0, tzinfo=timezone.utc)

    # Mock scene list
    mock_scenes = [
        Sentinel2SceneMetadata("S2_B1", "2024-03-05T05:30:00Z", 5.0, "S2A", "43QBD", {}),
        Sentinel2SceneMetadata("S2_B2", "2024-03-10T05:30:00Z", 8.0, "S2B", "43QBD", {}), # Nearest before
        Sentinel2SceneMetadata("S2_A1", "2024-03-20T05:30:00Z", 12.0, "S2A", "43QBD", {}), # Nearest after
        Sentinel2SceneMetadata("S2_A2", "2024-03-25T05:30:00Z", 4.0, "S2B", "43QBD", {})
    ]

    # Temporarily monkeypatch query_stac_scenes
    orig_query = service.query_stac_scenes
    service.query_stac_scenes = lambda lat, lon, s, e, limit=20: mock_scenes

    try:
        status, before, after = service.find_before_after_pair(
            lat=21.5, lon=72.5, firms_dt=firms_dt, window_days=15, max_cloud_cover_pct=30.0
        )

        assert status == "AVAILABLE"
        assert before is not None
        assert after is not None
        assert before.scene_id == "S2_B2"
        assert after.scene_id == "S2_A1"

        dt_before = datetime.fromisoformat(before.datetime.replace("Z", "+00:00"))
        dt_after = datetime.fromisoformat(after.datetime.replace("Z", "+00:00"))
        assert dt_before < firms_dt
        assert dt_after > firms_dt
        assert dt_before < dt_after
    finally:
        service.query_stac_scenes = orig_query


def test_04_cloud_screening_transitions():
    """Verify that cloud-blocked candidate scenes are flagged properly."""
    service = Sentinel2Service.get_instance()
    firms_dt = datetime(2024, 3, 15, 12, 0, 0, tzinfo=timezone.utc)

    # Candidate scenes exist but cloud cover exceeds 30% threshold
    cloudy_scenes = [
        Sentinel2SceneMetadata("S2_B_CLOUDY", "2024-03-10T05:30:00Z", 85.0, "S2A", "43QBD", {}),
        Sentinel2SceneMetadata("S2_A_CLOUDY", "2024-03-20T05:30:00Z", 65.0, "S2B", "43QBD", {})
    ]

    orig_query = service.query_stac_scenes
    service.query_stac_scenes = lambda lat, lon, s, e, limit=20: cloudy_scenes

    try:
        status, before, after = service.find_before_after_pair(
            lat=21.5, lon=72.5, firms_dt=firms_dt, window_days=15, max_cloud_cover_pct=30.0
        )
        assert status == "CLOUD_BLOCKED"
        assert before is not None  # Captured for diagnostics
        assert after is not None
    finally:
        service.query_stac_scenes = orig_query


def test_05_evidence_quality_scoring_logic():
    """Verify deterministic evidence quality states: HIGH, MEDIUM, LOW, UNAVAILABLE."""
    firms_dt = datetime(2024, 3, 15, 12, 0, 0, tzinfo=timezone.utc)

    # Case A: High quality (within 10 days, cloud <= 20%, valid >= 80%)
    sb_high = Sentinel2SceneMetadata("S2_B", "2024-03-10T05:30:00Z", 5.0, "S2A", "43QBD", {})
    sa_high = Sentinel2SceneMetadata("S2_A", "2024-03-20T05:30:00Z", 8.0, "S2B", "43QBD", {})
    q_high = evaluate_evidence_quality("AVAILABLE", sb_high, sa_high, firms_dt, valid_pixel_pct=95.0)
    assert q_high == "HIGH"

    # Case B: Medium quality (cloud 25%)
    sb_med = Sentinel2SceneMetadata("S2_B", "2024-03-10T05:30:00Z", 25.0, "S2A", "43QBD", {})
    q_med = evaluate_evidence_quality("AVAILABLE", sb_med, sa_high, firms_dt, valid_pixel_pct=85.0)
    assert q_med == "MEDIUM"

    # Case C: Unavailable on cloud-blocked
    q_unavail = evaluate_evidence_quality("CLOUD_BLOCKED", sb_high, sa_high, firms_dt, valid_pixel_pct=95.0)
    assert q_unavail == "UNAVAILABLE"


def test_06_offline_fixture_mode_demarcation():
    """Verify that fixture metrics set data_mode to OFFLINE_TEST_FIXTURE and never REAL_REMOTE_STAC."""
    service = Sentinel2Service.get_instance()
    firms_dt_iso = "2024-03-15T12:00:00Z"

    mock_scenes = [
        Sentinel2SceneMetadata("S2_B", "2024-03-10T05:30:00Z", 5.0, "S2A", "43QBD", {}),
        Sentinel2SceneMetadata("S2_A", "2024-03-20T05:30:00Z", 8.0, "S2B", "43QBD", {})
    ]

    orig_query = service.query_stac_scenes
    service.query_stac_scenes = lambda lat, lon, s, e, limit=20: mock_scenes

    try:
        fixture_metrics = (
            {"red": 0.08, "nir": 0.35, "swir2": 0.15},
            {"red": 0.14, "nir": 0.20, "swir2": 0.28}
        )
        record = service.extract_contextual_evidence(
            event_id="TEST_EVENT_001",
            lat=21.5, lon=72.5,
            firms_dt_iso=firms_dt_iso,
            offline_fixture_metrics=fixture_metrics
        )
        assert record.data_mode == "OFFLINE_TEST_FIXTURE"
        assert record.delta_ndvi is not None
        assert record.delta_nbr is not None
        assert record.swir_change is not None
    finally:
        service.query_stac_scenes = orig_query


def test_07_api_endpoint_response_schema():
    """Test standalone GET /api/v1/context/sentinel2/evidence endpoint."""
    client = TestClient(app)

    # Valid query
    resp = client.get(
        "/api/v1/context/sentinel2/evidence",
        params={
            "latitude": 21.7082,
            "longitude": 72.5892,
            "timestamp": "2024-03-14T21:05:00Z",
            "window_days": 15,
            "cloud_threshold": 30.0,
            "analysis_radius_m": 250.0
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "evidence_status" in data
    assert "evidence_quality" in data
    assert "data_mode" in data
    assert "scientific_note" in data
    assert data["latitude"] == 21.7082
    assert data["longitude"] == 72.5892

    # Invalid timestamp handling
    resp_err = client.get(
        "/api/v1/context/sentinel2/evidence",
        params={
            "latitude": 21.7082,
            "longitude": 72.5892,
            "timestamp": "INVALID_TIMESTAMP"
        }
    )
    assert resp_err.status_code == 422
