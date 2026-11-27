"""
AgniSense AI — Label Matching & Conflict Resolution Engine Unit Tests
Tests spatial/temporal tolerances, independent reference matching, conflict detection,
and strict weak/synthetic label quarantine.
"""

from datetime import datetime, timezone
import pytest
from app.ml.label_matching import (
    match_vnf_flares,
    match_industrial_incidents,
    match_mining_footprints,
    match_wildfire_perimeters,
    match_and_reconcile_labels
)
from app.ml.dataset import (
    MLRecord,
    filter_valid_training_records,
    filter_evaluation_ready_records,
    filter_weak_labeled_records,
    filter_conflicted_records
)


@pytest.fixture
def sample_vnf_clusters():
    return [
        {
            "cluster_id": "VNF_001",
            "name": "Hazira Flare Stack",
            "latitude": 21.1180,
            "longitude": 72.6450,
            "combustion_temperature_k": 1720.0,
            "radiant_heat_mw": 32.5,
            "source_catalog": "NOAA_VNF_3.0",
            "confidence": 0.95
        }
    ]


@pytest.fixture
def sample_incidents():
    return [
        {
            "incident_id": "INC_001",
            "facility_name": "Dahej Petrochemical Storage Tank Fire",
            "latitude": 21.7120,
            "longitude": 72.5760,
            "incident_start_utc": "2025-10-14T04:00:00Z",
            "incident_end_utc": "2025-10-15T02:00:00Z",
            "registry": "DISHA_REGULATORY_DISCLOSURE",
            "severity": "major",
            "confidence": 0.98
        }
    ]


@pytest.fixture
def sample_mines():
    return [
        {
            "mine_id": "MINE_001",
            "name": "Tadkeshwar Lignite Mine",
            "centroid_latitude": 21.3650,
            "centroid_longitude": 73.0720,
            "radius_km": 1.2,
            "source_dataset": "MAUS_ET_AL_2020",
            "confidence": 0.95
        }
    ]


@pytest.fixture
def sample_wildfires():
    return [
        {
            "fire_id": "WF_001",
            "name": "Shoolpaneshwar Forest Tract",
            "centroid_latitude": 21.6850,
            "centroid_longitude": 73.4900,
            "radius_km": 2.5,
            "burn_date_start": "2025-12-05T00:00:00Z",
            "burn_date_end": "2025-12-08T23:59:59Z",
            "sensor_product": "MODIS_MCD64A1",
            "confidence": 0.90
        }
    ]


def test_vnf_gas_flare_spatial_and_night_tolerance(sample_vnf_clusters):
    # Case 1: Night pass within 0.75 km -> MATCH
    match = match_vnf_flares(
        lat=21.1182,
        lon=72.6453,
        is_night=1,
        vnf_clusters=sample_vnf_clusters,
        max_dist_km=0.75
    )
    assert match is not None
    assert match.label == "GAS_FLARE"
    assert match.label_source == "VNF_REFERENCE"
    assert match.label_type == "REFERENCE_LABEL"
    assert match.match_distance_km < 0.1

    # Case 2: Day pass -> REJECT (VNF flare requires night overpass)
    match_day = match_vnf_flares(
        lat=21.1182,
        lon=72.6453,
        is_night=0,
        vnf_clusters=sample_vnf_clusters
    )
    assert match_day is None

    # Case 3: Distance outside tolerance (> 0.75 km) -> REJECT
    match_far = match_vnf_flares(
        lat=21.1500,
        lon=72.6800,
        is_night=1,
        vnf_clusters=sample_vnf_clusters,
        max_dist_km=0.75
    )
    assert match_far is None


def test_industrial_incident_spatial_and_temporal_matching(sample_incidents):
    # Case 1: Within 0.5 km and within incident time window -> MATCH
    acq_dt = datetime(2025, 10, 14, 12, 0, tzinfo=timezone.utc)
    match = match_industrial_incidents(
        lat=21.7122,
        lon=72.5761,
        acq_dt=acq_dt,
        incidents=sample_incidents,
        max_dist_km=0.50,
        max_time_delta_hours=12.0
    )
    assert match is not None
    assert match.label == "INDUSTRIAL_FIRE"
    assert match.label_source == "INDUSTRIAL_INCIDENT_REFERENCE"
    assert match.label_type == "REFERENCE_LABEL"
    assert match.match_time_delta_hours == 0.0

    # Case 2: Within 0.5 km but outside time window (> 12 hours) -> REJECT
    past_dt = datetime(2025, 10, 10, 12, 0, tzinfo=timezone.utc)
    match_past = match_industrial_incidents(
        lat=21.7122,
        lon=72.5761,
        acq_dt=past_dt,
        incidents=sample_incidents,
        max_dist_km=0.50,
        max_time_delta_hours=12.0
    )
    assert match_past is None


def test_conflict_detection_preserves_audit_trail(sample_vnf_clusters, sample_incidents, sample_mines, sample_wildfires):
    # Create an event located simultaneously near a gas flare and an industrial incident
    conflicted_event = {
        "latitude": 21.7120,
        "longitude": 72.5760,
        "daynight": "N",
        "acq_datetime": "2025-10-14T20:00:00Z"
    }

    # Synthetically add a flare at the exact same location
    coincident_flares = sample_vnf_clusters + [
        {
            "cluster_id": "VNF_COINCIDENT",
            "name": "Coincident Flare",
            "latitude": 21.7120,
            "longitude": 72.5760,
            "combustion_temperature_k": 1600.0,
            "radiant_heat_mw": 20.0,
            "source_catalog": "NOAA_VNF_3.0",
            "confidence": 0.90
        }
    ]

    reconciled = match_and_reconcile_labels(
        event=conflicted_event,
        vnf_clusters=coincident_flares,
        incidents=sample_incidents,
        mines=sample_mines,
        wildfires=sample_wildfires
    )

    assert reconciled["label_conflict"] is True
    assert reconciled["label"] == "CONFLICTED"
    assert reconciled["label_type"] == "UNLABELED"
    assert len(reconciled["conflicting_references"]) == 2


def test_agricultural_burning_marked_as_weak_label():
    # Seasonal daytime crop fire in rural area
    crop_event = {
        "latitude": 21.8500,
        "longitude": 73.1200,
        "daynight": "D",
        "acq_datetime": "2025-11-10T08:30:00Z",
        "land_cover_code": 40  # Cropland
    }

    reconciled = match_and_reconcile_labels(
        event=crop_event,
        vnf_clusters=[],
        incidents=[],
        mines=[],
        wildfires=[],
        allow_weak_agricultural=True
    )

    assert reconciled["label"] == "AGRICULTURAL_BURNING"
    assert reconciled["label_type"] == "WEAK_LABEL"
    assert reconciled["label_source"] == "CROPLAND_SEASONAL_HEURISTIC"
    assert reconciled["label_conflict"] is False


def test_evaluation_readiness_filters_quarantine_weak_and_synthetic():
    records = [
        MLRecord(
            event_id="rec_1",
            source="VIIRS",
            source_event_id="s1",
            features={},
            label="GAS_FLARE",
            label_source="VNF_REFERENCE",
            label_type="REFERENCE_LABEL"
        ),
        MLRecord(
            event_id="rec_2",
            source="VIIRS",
            source_event_id="s2",
            features={},
            label="AGRICULTURAL_BURNING",
            label_source="CROPLAND_SEASONAL_HEURISTIC",
            label_type="WEAK_LABEL"
        ),
        MLRecord(
            event_id="rec_3",
            source="VIIRS",
            source_event_id="s3",
            features={},
            label="GAS_FLARE",
            label_source="DEMO_SYNTHETIC",
            label_type="DEMO_SYNTHETIC"
        ),
        MLRecord(
            event_id="rec_4",
            source="VIIRS",
            source_event_id="s4",
            features={},
            label="CONFLICTED",
            label_source="CONFLICTED_REFERENCES",
            label_type="UNLABELED",
            label_conflict=True
        )
    ]

    # Primary benchmark evaluation filter
    eval_ready = filter_evaluation_ready_records(records)
    assert len(eval_ready) == 1
    assert eval_ready[0].event_id == "rec_1"

    # Weak labels filter
    weak = filter_weak_labeled_records(records)
    assert len(weak) == 1
    assert weak[0].event_id == "rec_2"

    # Conflicted records filter
    conflicted = filter_conflicted_records(records)
    assert len(conflicted) == 1
    assert conflicted[0].event_id == "rec_4"

    # Strict training filter (no synthetic, no weak)
    training = filter_valid_training_records(records, allow_synthetic=False, allow_weak=False)
    assert len(training) == 1
    assert training[0].event_id == "rec_1"
