"""
AgniSense AI — Phase 7A: ESA WorldCover Integration Test Suite
Verifies:
1. Valid coordinate validation
2. Invalid latitude rejection
3. Invalid longitude rejection
4. Coordinate handling (WGS84 EPSG:4326)
5. Deterministic point lookup
6. Actual categorical class-code preservation (e.g. 60 remains integer 60)
7. Human-readable class mapping from official legend
8. Unavailable WorldCover handling (timeouts, errors, missing raster)
9. No fabricated fallback (returns None / UNAVAILABLE, never 0 or 50)
10. Provenance correctness (WORLDCOVER vs UNAVAILABLE)
11. Dataset version metadata
12. FeatureBuilder integration
13. Exact 15-feature schema
14. Exact feature ordering (land_cover_code at position 14)
15. XGBoost inference with WorldCover populated
16. XGBoost inference with WorldCover missing (NaN/None)
17. TreeSHAP feature attributions with WorldCover populated
18. TreeSHAP feature attributions with WorldCover missing
19. Real event endpoint (/api/v1/ml/events/{event_id}/analyze) with WorldCover metadata
20. Demo vs Real separation (strict isolation)
"""

import math
import os
import tempfile
import pytest
import numpy as np
from datetime import datetime, timezone
import rasterio
from rasterio.transform import from_bounds
from starlette.testclient import TestClient

from app.main import app
from app.services.worldcover import (
    WorldCoverService,
    get_worldcover_service,
    validate_wgs84_coordinates,
    compute_worldcover_tile_name,
    ESA_WORLDCOVER_CLASSES,
    WORLDCOVER_METADATA,
)
from app.ml.feature_builder import FeatureBuilder, APPROVED_FEATURE_COLUMNS
from app.ml.inference import get_inference_service
from app.ml.event_analyzer import get_real_event_analyzer


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_real_event():
    return {
        "event_id": "FIRMS_N_5e488146ec3d1e4a74ca",
        "latitude": 21.7082,
        "longitude": 72.5892,
        "frp": 114.6,
        "bright_ti4": 367.0,
        "bright_t31": 305.2,
        "confidence": "nominal",
        "daynight": "N",
        "acq_datetime": datetime(2022, 10, 15, 21, 30, tzinfo=timezone.utc),
        "source": "NASA_FIRMS",
        "satellite": "VIIRS",
        "instrument": "VIIRS",
    }


@pytest.fixture
def temp_test_raster():
    """
    Creates a controlled local raster fixture strictly for unit-testing pixel sampling logic.
    Bounded to 21.0-24.0 N, 72.0-75.0 E. Pixel values assigned to class 50 (Built-up).
    """
    with tempfile.NamedTemporaryFile(suffix=".tif", delete=False) as tf:
        temp_path = tf.name

    width, height = 100, 100
    transform = from_bounds(72.0, 21.0, 75.0, 24.0, width, height)
    data = np.full((1, height, width), 50, dtype=np.uint8)

    with rasterio.open(
        temp_path,
        "w",
        driver="GTiff",
        height=height,
        width=width,
        count=1,
        dtype=np.uint8,
        crs="EPSG:4326",
        transform=transform,
    ) as dst:
        dst.write(data)

    yield temp_path

    if os.path.exists(temp_path):
        try:
            os.remove(temp_path)
        except OSError:
            pass


# ============================================================================
# 1. Valid coordinate validation
# ============================================================================
def test_01_valid_coordinates():
    validate_wgs84_coordinates(21.7082, 72.5892)
    validate_wgs84_coordinates(-45.0, 120.5)
    validate_wgs84_coordinates(0.0, 0.0)
    validate_wgs84_coordinates(90.0, 180.0)
    validate_wgs84_coordinates(-90.0, -180.0)


# ============================================================================
# 2. Invalid latitude rejection
# ============================================================================
def test_02_invalid_latitude():
    with pytest.raises(ValueError, match="Latitude"):
        validate_wgs84_coordinates(90.1, 72.0)
    with pytest.raises(ValueError, match="Latitude"):
        validate_wgs84_coordinates(-91.0, 72.0)
    with pytest.raises(ValueError, match="finite float"):
        validate_wgs84_coordinates(float("nan"), 72.0)
    with pytest.raises(ValueError, match="finite float"):
        validate_wgs84_coordinates(float("inf"), 72.0)


# ============================================================================
# 3. Invalid longitude rejection
# ============================================================================
def test_03_invalid_longitude():
    with pytest.raises(ValueError, match="Longitude"):
        validate_wgs84_coordinates(21.0, 180.1)
    with pytest.raises(ValueError, match="Longitude"):
        validate_wgs84_coordinates(21.0, -180.1)
    with pytest.raises(ValueError, match="finite float"):
        validate_wgs84_coordinates(21.0, float("nan"))
    with pytest.raises(ValueError, match="finite float"):
        validate_wgs84_coordinates(21.0, float("-inf"))


# ============================================================================
# 4. Correct tile calculation & coordinate handling (WGS84 EPSG:4326)
# ============================================================================
def test_04_tile_grid_calculation():
    # India / Gujarat
    tile_in = compute_worldcover_tile_name(21.7082, 72.5892)
    assert tile_in == "ESA_WorldCover_10m_2021_v200_N21E072_Map.tif"

    # Southern & Western hemisphere coordinates
    tile_sw = compute_worldcover_tile_name(-2.5, -44.5)
    assert tile_sw == "ESA_WorldCover_10m_2021_v200_S03W045_Map.tif"

    # Equator & Prime Meridian
    tile_eq = compute_worldcover_tile_name(0.5, 0.5)
    assert tile_eq == "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif"


# ============================================================================
# 5. Deterministic point lookup on controlled fixture
# ============================================================================
def test_05_deterministic_point_lookup_fixture(temp_test_raster):
    svc = WorldCoverService()
    res = svc.lookup(22.0, 73.0, raster_path_override=temp_test_raster)
    assert res["lookup_status"] == "AVAILABLE"
    assert res["land_cover_code"] == 50
    assert res["land_cover_label"] == "Built-up"


# ============================================================================
# 6. Actual class-code preservation & 7. Human-readable class mapping
# ============================================================================
def test_06_and_07_class_code_preservation_and_mapping():
    # Check all official ESA WorldCover 2021 v200 class codes
    expected = {
        10: "Tree cover",
        20: "Shrubland",
        30: "Grassland",
        40: "Cropland",
        50: "Built-up",
        60: "Bare / sparse vegetation",
        70: "Snow and ice",
        80: "Permanent water bodies",
        90: "Herbaceous wetland",
        95: "Mangroves",
        100: "Moss and lichen",
    }
    assert ESA_WORLDCOVER_CLASSES == expected


# ============================================================================
# 8. Unavailable WorldCover handling (non-existent file / network failure)
# ============================================================================
def test_08_unavailable_worldcover_handling():
    svc = WorldCoverService(timeout_seconds=1)
    res = svc.lookup(21.7, 72.5, raster_path_override="non_existent_raster_path_xyz.tif")
    assert res["lookup_status"] == "UNAVAILABLE"
    assert res["land_cover_code"] is None
    assert res["land_cover_label"] is None


# ============================================================================
# 9. No fabricated fallback (never return 0, 50, or default int on failure)
# ============================================================================
def test_09_no_fabricated_fallback():
    svc = WorldCoverService()
    res = svc.lookup(0.0, 0.0, raster_path_override="http://invalid-url-domain.test/bogus.tif")
    assert res["land_cover_code"] is None
    assert res["lookup_status"] == "UNAVAILABLE"


# ============================================================================
# 10. Provenance correctness & 11. Dataset version metadata
# ============================================================================
def test_10_and_11_provenance_and_version_metadata():
    svc = WorldCoverService()
    res = svc.lookup(21.7, 72.5, raster_path_override="invalid.tif")
    assert res["source"] == "ESA_WORLDCOVER"
    assert res["dataset_version"] == "2021_v200"
    assert res["resolution_m"] == 10


# ============================================================================
# 12. FeatureBuilder integration with WorldCover lookup
# ============================================================================
def test_12_feature_builder_integration(sample_real_event):
    # With a working lookup
    def mock_lookup(lat, lon):
        return {
            "land_cover_code": 60,
            "land_cover_label": "Bare / sparse vegetation",
            "lookup_status": "AVAILABLE",
            "note": "ESA WorldCover 10m 2021 v200: Bare / sparse vegetation (Code 60)"
        }

    vector, feats, prov = FeatureBuilder.build(sample_real_event, worldcover_lookup=mock_lookup)
    assert vector.land_cover_code == 60
    assert feats["land_cover_code"] == 60

    wc_prov = next(p for p in prov if p.feature == "land_cover_code")
    assert wc_prov.available is True
    assert wc_prov.provenance_type == "WORLDCOVER"
    assert wc_prov.value == 60
    assert "Bare / sparse vegetation" in wc_prov.note

    # With missing lookup
    vector_unavail, feats_unavail, prov_unavail = FeatureBuilder.build(sample_real_event, worldcover_lookup=None)
    assert vector_unavail.land_cover_code is None
    assert feats_unavail["land_cover_code"] is None

    wc_prov_un = next(p for p in prov_unavail if p.feature == "land_cover_code")
    assert wc_prov_un.available is False
    assert wc_prov_un.provenance_type == "UNAVAILABLE"
    assert wc_prov_un.value is None


# ============================================================================
# 13. Exact 15-feature schema & 14. Exact feature ordering
# ============================================================================
def test_13_and_14_exact_schema_and_ordering(sample_real_event):
    vector, feats, prov = FeatureBuilder.build(sample_real_event)
    assert len(APPROVED_FEATURE_COLUMNS) == 15
    assert APPROVED_FEATURE_COLUMNS[14] == "land_cover_code"
    assert list(feats.keys()) == APPROVED_FEATURE_COLUMNS
    assert len(prov) == 15
    assert [p.feature for p in prov] == APPROVED_FEATURE_COLUMNS

    ordered = vector.to_ordered_list()
    assert len(ordered) == 15
    assert ordered[14] == vector.land_cover_code


# ============================================================================
# 15. XGBoost inference with WorldCover populated & 16. Missing (NaN)
# ============================================================================
def test_15_and_16_xgboost_inference_with_and_without_worldcover(sample_real_event):
    inference_svc = get_inference_service()

    # Populated (class 60)
    vec_pop, _, _ = FeatureBuilder.build(sample_real_event, worldcover_lookup=lambda lat, lon: 60)
    res_pop = inference_svc.predict_multiclass(vec_pop)
    assert res_pop["predicted_class"] in ("GAS_FLARE", "INDUSTRIAL_FIRE", "MINING", "WILDFIRE")
    assert 0.0 <= res_pop["probability"] <= 1.0

    # Missing (None -> native NaN in XGBoost DMatrix)
    vec_missing, _, _ = FeatureBuilder.build(sample_real_event, worldcover_lookup=None)
    res_missing = inference_svc.predict_multiclass(vec_missing)
    assert res_missing["predicted_class"] in ("GAS_FLARE", "INDUSTRIAL_FIRE", "MINING", "WILDFIRE")
    assert 0.0 <= res_missing["probability"] <= 1.0


# ============================================================================
# 17. TreeSHAP with WorldCover populated & 18. Missing (NaN)
# ============================================================================
def test_17_and_18_treeshap_additivity_with_and_without_worldcover(sample_real_event):
    inference_svc = get_inference_service()

    # Populated
    vec_pop, _, _ = FeatureBuilder.build(sample_real_event, worldcover_lookup=lambda lat, lon: 60)
    shap_pop = inference_svc.explain(vec_pop, model_type="multiclass", event_id="test_pop")
    assert shap_pop["additivity_verified"] is True

    # Missing
    vec_missing, _, _ = FeatureBuilder.build(sample_real_event, worldcover_lookup=None)
    shap_missing = inference_svc.explain(vec_missing, model_type="multiclass", event_id="test_missing")
    assert shap_missing["additivity_verified"] is True


# ============================================================================
# 19. Real event endpoint with WorldCover metadata
# ============================================================================
def test_19_real_event_endpoint_worldcover(client):
    resp = client.post("/api/v1/ml/events/FIRMS_N_5e488146ec3d1e4a74ca/analyze?model_type=multiclass")
    assert resp.status_code == 200
    data = resp.json()

    assert "worldcover" in data
    wc = data["worldcover"]
    assert "available" in wc
    assert isinstance(wc["available"], bool)
    assert wc["source"] == "ESA_WORLDCOVER"
    assert wc["dataset_version"] == "2021_v200"
    assert wc["resolution_m"] == 10

    # If live S3 query was successful, check class code
    if wc["available"]:
        assert wc["class_code"] in ESA_WORLDCOVER_CLASSES
        assert wc["class_label"] == ESA_WORLDCOVER_CLASSES[wc["class_code"]]


# ============================================================================
# 20. Demo vs Real mode separation
# ============================================================================
def test_20_demo_vs_real_mode_separation(client):
    resp = client.post("/api/v1/ml/events/fake_demo_synthetic_id/analyze")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()
