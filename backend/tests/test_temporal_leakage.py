"""
AgniSense AI — Temporal Lookahead & Label Leakage Unit Tests (Phase 4A.2)
Tests strict t < T persistence and baseline lookahead guards, cross-satellite preservation,
and multi-region spatial split leak-free guarantees.
"""

from datetime import datetime, timezone, timedelta
import pytest
from app.ml.features import (
    calculate_leak_free_persistence,
    calculate_leak_free_baseline_deviation,
    build_feature_vector
)
from app.ml.dataset import (
    MLRecord,
    GroupedSpatialSplitter,
    TemporalSplitter
)
from app.services.firms import generate_deterministic_event_id


def test_persistence_strict_temporal_lookahead_guard():
    """
    CRITICAL TEST: Verifies that adding future events (t > T) does NOT alter
    the persistence or night ratio calculated for an event at timestamp T.
    """
    base_lat, base_lon = 21.1180, 72.6450
    t_target = datetime(2024, 6, 15, 12, 0, tzinfo=timezone.utc)

    # 3 historical events before t_target (within 7 and 30 days)
    past_events = [
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target - timedelta(days=2), "daynight": "N"},
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target - timedelta(days=5), "daynight": "N"},
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target - timedelta(days=20), "daynight": "D"},
    ]

    # Calculate persistence with strictly past events
    res_clean = calculate_leak_free_persistence(base_lat, base_lon, t_target, past_events)
    assert res_clean["persistence_7d"] == 2
    assert res_clean["persistence_30d"] == 3
    assert res_clean["night_ratio"] == pytest.approx(2 / 3, 0.01)

    # Now introduce future events and a coincident event (t = t_target and t > t_target)
    contaminated_events = past_events + [
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target, "daynight": "N"},  # Coincident event
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target + timedelta(days=1), "daynight": "N"},  # Future +1d
        {"latitude": base_lat, "longitude": base_lon, "acq_datetime": t_target + timedelta(days=4), "daynight": "N"},  # Future +4d
    ]

    # Calculate persistence on the contaminated history
    res_guarded = calculate_leak_free_persistence(base_lat, base_lon, t_target, contaminated_events)

    # Must be 100% identical to the clean past calculation! Future events must have ZERO influence!
    assert res_guarded["persistence_7d"] == res_clean["persistence_7d"], "Future events leaked into persistence_7d!"
    assert res_guarded["persistence_30d"] == res_clean["persistence_30d"], "Future events leaked into persistence_30d!"
    assert res_guarded["night_ratio"] == res_clean["night_ratio"], "Future events leaked into night_ratio!"


def test_baseline_deviation_strict_temporal_lookahead_guard():
    """
    CRITICAL TEST: Verifies that future FRP spikes at a facility do NOT alter
    the historical baseline deviation calculated for an event at timestamp T.
    """
    t_target = datetime(2024, 6, 15, 12, 0, tzinfo=timezone.utc)
    fac_id = "FAC_TEST_01"

    # Facility history before t_target: mean FRP = 20.0 MW
    past_detections = [
        {"facility_id": fac_id, "frp": 20.0, "acq_datetime": t_target - timedelta(days=10)},
        {"facility_id": fac_id, "frp": 20.0, "acq_datetime": t_target - timedelta(days=5)},
    ]

    # Event at T has FRP = 60.0 MW -> Surge multiple = 60 / 20 = 3.0x
    dev_clean = calculate_leak_free_baseline_deviation(60.0, t_target, fac_id, past_detections)
    assert dev_clean == 3.0

    # Introduce a massive catastrophic explosion in the future (t > T)
    contaminated_detections = past_detections + [
        {"facility_id": fac_id, "frp": 200.0, "acq_datetime": t_target + timedelta(days=2)},
        {"facility_id": fac_id, "frp": 300.0, "acq_datetime": t_target + timedelta(days=3)},
    ]

    dev_guarded = calculate_leak_free_baseline_deviation(60.0, t_target, fac_id, contaminated_detections)
    # The baseline deviation at timestamp T must remain 3.0x, NOT dragged down by the future surge!
    assert dev_guarded == 3.0, "Future surge leaked into historical baseline deviation!"


def test_cross_satellite_preservation():
    """
    Verifies that simultaneous or near-simultaneous passes by different satellites
    (e.g., S-NPP and NOAA-20) are preserved as distinct valid observations.
    """
    dt = datetime(2024, 3, 14, 21, 5, tzinfo=timezone.utc)
    lat, lon = 22.3520, 69.8650

    id_snpp = generate_deterministic_event_id("VIIRS_ARCHIVE", "SNPP", lat, lon, dt)
    id_noaa20 = generate_deterministic_event_id("VIIRS_ARCHIVE", "NOAA20", lat, lon, dt)

    assert id_snpp != id_noaa20, "Observations from distinct satellites must not collide"


def test_multi_region_spatial_split_leak_free():
    """
    Verifies that GroupedSpatialSplitter partitions facilities and spatial grid cells
    across multiple regions (Gujarat, Maharashtra, Odisha, Jharkhand) without leakage.
    """
    records = []
    facilities = ["FAC_GUJ_HAZIRA", "FAC_MAH_URAN", "FAC_ODI_TALCHER", "FAC_JHK_JHARIA"]
    for i, fac in enumerate(facilities):
        for rep in range(4):
            records.append(
                MLRecord(
                    event_id=f"evt_{fac}_{rep}",
                    source="VIIRS",
                    source_event_id=f"src_{fac}_{rep}",
                    features={"frp": 20.0},
                    label="GAS_FLARE",
                    label_source="VNF_REFERENCE",
                    label_type="REFERENCE_LABEL",
                    split_group=f"facility_{fac}"
                )
            )

    splitter = GroupedSpatialSplitter(train_ratio=0.50, val_ratio=0.25, seed=42)
    train, val, test = splitter.split(records)

    train_facs = {r.split_group for r in train}
    val_facs = {r.split_group for r in val}
    test_facs = {r.split_group for r in test}

    assert not (train_facs & val_facs), "Leakage between train and val partitions!"
    assert not (train_facs & test_facs), "Leakage between train and test partitions!"
    assert not (val_facs & test_facs), "Leakage between val and test partitions!"
