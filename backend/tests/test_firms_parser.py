"""
Test Suite: NASA FIRMS CSV Parser, Validation, Normalization, and Deduplication
Covers Cases B, C, D, E, F, G using synthetic test fixtures (no live network requests).
"""

from datetime import datetime, timezone
import pytest
from app.services.firms import (
    parse_firms_datetime,
    generate_deterministic_event_id,
    parse_firms_csv_row,
    parse_firms_csv_content,
    REQUIRED_FIRMS_COLUMNS
)

# Clearly labeled synthetic test fixture for unit testing (not production data)
SAMPLE_FIRMS_CSV_FIXTURE = """latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_t31,frp,daynight
21.7155,72.5842,368.4,0.39,0.36,2026-09-10,1422,N,VIIRS,nominal,2.0NRT,304.2,114.6,N
22.3562,69.8642,342.1,0.41,0.37,2026-09-10,1422,N,VIIRS,high,2.0NRT,298.5,64.2,N
21.6840,72.5210,318.0,0.40,0.36,2026-09-10,1422,N,VIIRS,low,2.0NRT,292.0,14.8,N
"""

MALFORMED_CSV_FIXTURE = """latitude,longitude,bright_ti4,acq_date,acq_time,satellite,instrument,confidence,frp,daynight
21.7155,72.5842,368.4,2026-09-10,1422,N,VIIRS,nominal,114.6,N
999.99,72.5842,368.4,2026-09-10,1422,N,VIIRS,nominal,114.6,N
21.7155,72.5842,368.4,2026-09-10,INVALID_TIME,N,VIIRS,nominal,114.6,N
21.7155,72.5842,NOT_A_NUMBER,2026-09-10,1422,N,VIIRS,nominal,114.6,N
"""


def test_case_b_firms_csv_parsing():
    """Case B: Verifies parsing of structured FIRMS CSV into normalized records."""
    records, total, rejected = parse_firms_csv_content(SAMPLE_FIRMS_CSV_FIXTURE, "VIIRS_NOAA20_NRT")
    assert total == 3
    assert rejected == 0
    assert len(records) == 3

    first = records[0]
    assert first["latitude"] == pytest.approx(21.7155)
    assert first["longitude"] == pytest.approx(72.5842)
    assert first["bright_ti4"] == pytest.approx(368.4)
    assert first["bright_t31"] == pytest.approx(304.2)
    assert first["frp"] == pytest.approx(114.6)
    assert first["daynight"] == "N"
    assert first["source"] == "VIIRS_NOAA20_NRT"
    assert first["source_event_id"].startswith("FIRMS_")


def test_case_c_required_column_validation():
    """Case C: Verifies that rows missing mandatory FIRMS columns are rejected."""
    incomplete_row = {
        "latitude": "21.7155",
        "longitude": "72.5842",
        # missing bright_ti4, acq_date, acq_time, frp, daynight, etc.
    }
    result = parse_firms_csv_row(incomplete_row, "TEST_FEED")
    assert result is None


def test_case_d_datetime_normalization():
    """Case D: Verifies combination of acq_date + acq_time into timezone-aware UTC datetime."""
    # Standard 4-digit time
    dt = parse_firms_datetime("2026-09-10", "1422")
    assert dt == datetime(2026, 9, 10, 14, 22, 0, tzinfo=timezone.utc)

    # 3-digit time (morning hours e.g. 9:30 AM -> "930" or "0930")
    dt_morning = parse_firms_datetime("2026-08-15", "930")
    assert dt_morning == datetime(2026, 8, 15, 9, 30, 0, tzinfo=timezone.utc)


def test_case_e_source_event_id_generation():
    """Case E: Verifies deterministic source event ID generation."""
    dt = datetime(2026, 9, 10, 14, 22, 0, tzinfo=timezone.utc)
    id1 = generate_deterministic_event_id("VIIRS_N20", "NOAA-20", 21.7155, 72.5842, dt)
    id2 = generate_deterministic_event_id("VIIRS_N20", "NOAA-20", 21.7155, 72.5842, dt)

    assert id1 == id2
    assert id1.startswith("FIRMS_NOAA-20_")


def test_case_f_duplicate_handling():
    """Case F: Verifies idempotent ID generation prevents duplicate events for same satellite overpass."""
    dt = datetime(2026, 9, 10, 14, 22, 0, tzinfo=timezone.utc)
    # Slight float precision difference within 4 decimal places should produce identical ID
    id_a = generate_deterministic_event_id("VIIRS_N20", "NOAA-20", 21.7155001, 72.5842001, dt)
    id_b = generate_deterministic_event_id("VIIRS_N20", "NOAA-20", 21.7155002, 72.5842002, dt)
    assert id_a == id_b

    # Different time or location yields distinct ID
    dt_diff = datetime(2026, 9, 10, 15, 0, 0, tzinfo=timezone.utc)
    id_c = generate_deterministic_event_id("VIIRS_N20", "NOAA-20", 21.7155, 72.5842, dt_diff)
    assert id_a != id_c


def test_case_g_invalid_row_handling():
    """Case G: Verifies that invalid coordinates, malformed numbers, and unparseable times are rejected cleanly."""
    valid_records, total, rejected = parse_firms_csv_content(MALFORMED_CSV_FIXTURE, "TEST_FEED")
    # First row is valid, next 3 are malformed (lat > 90, invalid time string, non-numeric brightness)
    assert total == 4
    assert len(valid_records) == 1
    assert rejected == 3
