"""
AgniSense AI — NASA FIRMS Active Fire Ingestion Service
Client for fetching, normalizing, validating, and deduplicating active thermal anomaly data
from the NASA Fire Information for Resource Management System (FIRMS).
"""

import io
import csv
import hashlib
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple, Optional
import httpx
from ..core.config import settings

logger = logging.getLogger(__name__)

# Required columns in NASA FIRMS VIIRS active fire CSV feeds
REQUIRED_FIRMS_COLUMNS = {
    "latitude",
    "longitude",
    "bright_ti4",
    "acq_date",
    "acq_time",
    "satellite",
    "instrument",
    "confidence",
    "frp",
    "daynight"
}


def parse_firms_datetime(acq_date_str: str, acq_time_str: str) -> datetime:
    """
    Combines FIRMS acq_date ('YYYY-MM-DD') and acq_time ('HHMM' or 'HMM')
    into a timezone-aware UTC datetime.
    """
    clean_date = acq_date_str.strip()
    clean_time = acq_time_str.strip().zfill(4)  # Ensure 4 digits, e.g. "930" -> "0930"

    dt_str = f"{clean_date} {clean_time}"
    dt = datetime.strptime(dt_str, "%Y-%m-%d %H%M")
    return dt.replace(tzinfo=timezone.utc)


def generate_deterministic_event_id(
    source: str,
    satellite: str,
    latitude: float,
    longitude: float,
    acq_datetime: datetime
) -> str:
    """
    Generates a deterministic unique source event identifier to ensure idempotent
    ingestion. Rounds spatial coordinates to 4 decimal places (~11 meters) to
    prevent floating point discrepancies.
    """
    lat_key = f"{latitude:.4f}"
    lon_key = f"{longitude:.4f}"
    time_key = acq_datetime.isoformat()
    raw_key = f"{source}:{satellite}:{lat_key}:{lon_key}:{time_key}"
    hash_digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:20]
    return f"FIRMS_{satellite}_{hash_digest}"


def parse_firms_csv_row(row: Dict[str, str], source_name: str) -> Optional[Dict[str, Any]]:
    """
    Validates and normalizes a single row from a NASA FIRMS CSV.
    Returns normalized dictionary or None if row is malformed.
    """
    # Normalize row keys to lowercase stripped strings
    normalized_row = {k.strip().lower(): v.strip() for k, v in row.items()}

    # Check for required fields
    for col in REQUIRED_FIRMS_COLUMNS:
        if col not in normalized_row or not normalized_row[col]:
            logger.warning(f"Skipping malformed FIRMS row: missing required column '{col}'")
            return None

    try:
        latitude = float(normalized_row["latitude"])
        longitude = float(normalized_row["longitude"])
        if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
            logger.warning(f"Invalid coordinates: ({latitude}, {longitude})")
            return None

        bright_ti4 = float(normalized_row["bright_ti4"])
        bright_t31 = float(normalized_row["bright_t31"]) if normalized_row.get("bright_t31") else None
        frp = float(normalized_row["frp"])
        if frp < 0.0:
            frp = 0.0

        acq_datetime = parse_firms_datetime(
            normalized_row["acq_date"],
            normalized_row["acq_time"]
        )

        daynight = normalized_row["daynight"].upper()
        if daynight not in ("D", "N"):
            daynight = "D"

        satellite = normalized_row.get("satellite", "VIIRS")
        instrument = normalized_row.get("instrument", "VIIRS")
        confidence = normalized_row.get("confidence", "nominal")

        source_event_id = generate_deterministic_event_id(
            source=source_name,
            satellite=satellite,
            latitude=latitude,
            longitude=longitude,
            acq_datetime=acq_datetime
        )

        return {
            "source": source_name,
            "source_event_id": source_event_id,
            "latitude": latitude,
            "longitude": longitude,
            "acq_datetime": acq_datetime,
            "satellite": satellite,
            "instrument": instrument,
            "confidence": confidence,
            "bright_ti4": bright_ti4,
            "bright_t31": bright_t31,
            "frp": frp,
            "daynight": daynight,
        }
    except (ValueError, TypeError) as exc:
        logger.warning(f"Error parsing FIRMS row values: {exc}")
        return None


def parse_firms_csv_content(csv_text: str, source_name: str) -> Tuple[List[Dict[str, Any]], int, int]:
    """
    Parses full CSV content string into a list of normalized event records.
    Returns: (valid_records, total_rows, rejected_rows)
    """
    if not csv_text or not csv_text.strip():
        return [], 0, 0

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    valid_records = []
    total_rows = 0
    rejected_rows = 0

    for row in reader:
        total_rows += 1
        parsed = parse_firms_csv_row(row, source_name)
        if parsed is not None:
            valid_records.append(parsed)
        else:
            rejected_rows += 1

    return valid_records, total_rows, rejected_rows


class FIRMSClient:
    """
    HTTP client for NASA FIRMS REST API active fire data.
    """

    def __init__(
        self,
        map_key: Optional[str] = None,
        base_url: Optional[str] = None,
        source: Optional[str] = None
    ):
        self.map_key = map_key or settings.FIRMS_MAP_KEY
        self.base_url = (base_url or settings.FIRMS_BASE_URL).rstrip("/")
        self.source = source or settings.FIRMS_SOURCE

    def is_configured(self) -> bool:
        return bool(self.map_key and len(self.map_key.strip()) > 5)

    async def fetch_area_fires(
        self,
        min_lon: float,
        min_lat: float,
        max_lon: float,
        max_lat: float,
        days: int = 1,
        timeout_seconds: float = 20.0
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Fetches active thermal anomaly CSV from NASA FIRMS Area API.
        
        URL Pattern:
        {BASE_URL}/api/area/csv/{MAP_KEY}/{SOURCE}/{min_lon},{min_lat},{max_lon},{max_lat}/{days}
        """
        if not self.is_configured():
            raise ValueError(
                "NASA FIRMS MAP_KEY is not configured. "
                "Set FIRMS_MAP_KEY in backend/.env to enable live ingestion."
            )

        bbox_str = f"{min_lon},{min_lat},{max_lon},{max_lat}"
        url = f"{self.base_url}/api/area/csv/{self.map_key}/{self.source}/{bbox_str}/{days}"

        logger.info(f"Requesting NASA FIRMS data for BBOX [{bbox_str}] source [{self.source}]...")

        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            try:
                response = await client.get(url)
            except httpx.TimeoutException:
                logger.error("NASA FIRMS API request timed out.")
                raise TimeoutError("Connection to NASA FIRMS API timed out.")
            except httpx.RequestError as exc:
                logger.error(f"NASA FIRMS network request failed: {exc}")
                raise ConnectionError(f"Failed to reach NASA FIRMS: {str(exc)}")

        if response.status_code == 403:
            raise PermissionError("NASA FIRMS returned HTTP 403 Forbidden. Verify your FIRMS_MAP_KEY.")
        elif response.status_code == 429:
            raise RuntimeError("NASA FIRMS rate limit reached (HTTP 429). Please retry later.")
        elif response.status_code != 200:
            raise RuntimeError(f"NASA FIRMS returned HTTP {response.status_code}: {response.text[:200]}")

        # NASA returns error messages inside 200 responses in some error modes (e.g. "Invalid MAP_KEY")
        if "Invalid MAP_KEY" in response.text:
            raise PermissionError("NASA FIRMS reported 'Invalid MAP_KEY'. Please check credentials.")

        valid_records, total_rows, rejected_rows = parse_firms_csv_content(response.text, self.source)

        meta = {
            "total_fetched": total_rows,
            "valid": len(valid_records),
            "rejected": rejected_rows,
            "source": self.source,
            "bbox": bbox_str,
            "days": days
        }

        return valid_records, meta
