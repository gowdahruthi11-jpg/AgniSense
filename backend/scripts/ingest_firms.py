"""
AgniSense AI — NASA FIRMS Data Ingestion Pipeline CLI
Fetches, normalizes, deduplicates, and inserts active thermal anomalies into PostgreSQL/PostGIS.
"""

import os
import sys
import asyncio
import logging
from typing import Optional
from dotenv import load_dotenv

# Ensure backend root is on sys.path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, BACKEND_ROOT)

load_dotenv(os.path.join(BACKEND_ROOT, ".env"))

from app.core.config import settings
from app.core.database import get_engine, get_session_factory, check_db_connection, init_db
from app.models.thermal_event import ThermalEvent
from app.services.firms import FIRMSClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ingest_firms")


# Default bounding box: Gujarat / Dahej / Gulf of Khambhat industrial corridor
# [min_lon, min_lat, max_lon, max_lat]
DEFAULT_BBOX = (68.5, 20.0, 74.5, 24.5)


async def run_ingestion(
    bbox: tuple = DEFAULT_BBOX,
    days: int = 1,
    source: Optional[str] = None
):
    logger.info("==================================================")
    logger.info("AGNISENSE AI — NASA FIRMS INGESTION PIPELINE")
    logger.info("==================================================")

    # 1. Check database connectivity
    db_status = check_db_connection()
    if not db_status["connected"]:
        logger.error(f"Cannot ingest: Database unavailable ({db_status['status']}).")
        logger.error(f"Details: {db_status.get('message')}")
        logger.info("Please start PostgreSQL/PostGIS or configure DATABASE_URL in backend/.env.")
        return False

    # Initialize tables if necessary
    init_db()

    # 2. Check NASA FIRMS configuration
    client = FIRMSClient(source=source)
    if not client.is_configured():
        logger.error("Cannot ingest: FIRMS_MAP_KEY is not configured.")
        logger.info("To obtain a free API key, visit: https://firms.modaps.eosdis.nasa.gov/api/map_key/")
        logger.info("Set FIRMS_MAP_KEY in backend/.env to run live ingestion.")
        return False

    min_lon, min_lat, max_lon, max_lat = bbox
    logger.info(f"Target BBOX: [{min_lon}, {min_lat}, {max_lon}, {max_lat}] (Gujarat industrial corridor)")
    logger.info(f"Sensor Feed: {client.source} (Last {days} day(s))")

    # 3. Fetch from NASA FIRMS
    try:
        records, meta = await client.fetch_area_fires(
            min_lon=min_lon,
            min_lat=min_lat,
            max_lon=max_lon,
            max_lat=max_lat,
            days=days
        )
    except Exception as exc:
        logger.error(f"FIRMS fetch failed: {exc}")
        return False

    logger.info(f"Fetched {meta['total_fetched']} raw records ({meta['valid']} valid, {meta['rejected']} rejected).")

    if not records:
        logger.info("No active thermal detections returned for this window. Ingestion complete.")
        return True

    # 4. Deduplicate and insert records into database
    session_factory = get_session_factory()
    session = session_factory()

    inserted_count = 0
    skipped_duplicates = 0

    try:
        # Query existing source_event_ids in this batch
        event_ids = [r["source_event_id"] for r in records]
        existing_ids = set(
            session.query(ThermalEvent.source_event_id)
            .filter(ThermalEvent.source == client.source)
            .filter(ThermalEvent.source_event_id.in_(event_ids))
            .all()
        )
        existing_id_set = {row[0] for row in existing_ids}

        for record in records:
            event_id = record["source_event_id"]
            if event_id in existing_id_set:
                skipped_duplicates += 1
                continue

            # Construct PostGIS WKT Point: POINT(lon lat)
            geom_wkt = f"SRID=4326;POINT({record['longitude']} {record['latitude']})"

            event = ThermalEvent(
                source=record["source"],
                source_event_id=record["source_event_id"],
                latitude=record["latitude"],
                longitude=record["longitude"],
                acq_datetime=record["acq_datetime"],
                satellite=record["satellite"],
                instrument=record["instrument"],
                confidence=record["confidence"],
                bright_ti4=record["bright_ti4"],
                bright_t31=record["bright_t31"],
                frp=record["frp"],
                daynight=record["daynight"],
                geom=geom_wkt
            )
            session.add(event)
            existing_id_set.add(event_id)
            inserted_count += 1

        session.commit()
    except Exception as exc:
        session.rollback()
        logger.error(f"Database insertion failed: {exc}")
        return False
    finally:
        session.close()

    logger.info("--------------------------------------------------")
    logger.info(f"Ingestion Results Summary:")
    logger.info(f"  Total Rows Fetched:  {meta['total_fetched']}")
    logger.info(f"  Valid Records:       {meta['valid']}")
    logger.info(f"  Malformed/Rejected:  {meta['rejected']}")
    logger.info(f"  New Records Inserted:{inserted_count}")
    logger.info(f"  Duplicates Skipped:  {skipped_duplicates}")
    logger.info("--------------------------------------------------")
    return True


if __name__ == "__main__":
    success = asyncio.run(run_ingestion())
    sys.exit(0 if success else 1)
