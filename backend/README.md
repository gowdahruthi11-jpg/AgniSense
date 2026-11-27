# AgniSense AI — Backend & NASA FIRMS Ingestion Service

Geospatial intelligence backend service for NASA FIRMS VIIRS active thermal anomaly ingestion, PostGIS spatial indexing, and industrial facility baseline monitoring.

---

## 1. Architecture Overview

```
NASA FIRMS API (VIIRS 375m)
           ↓
FIRMSClient (app/services/firms.py)
   - BBOX Area Query
   - Column Validation & CSV Normalization
   - Deterministic SHA-256 Deduplication ID
           ↓
PostgreSQL 16 + PostGIS 3.4
   - Point Geometry (EPSG:4326) with Spatial Index
   - Unique Constraint (source, source_event_id)
           ↓
FastAPI Application (app/main.py)
   - GET /api/v1/health
   - GET /api/v1/events (Spatial & Temporal Filtering)
   - GET /api/v1/events/{id}
   - GET /api/v1/facilities
   - GET /api/v1/facilities/{id}
   - GET /api/v1/analytics/summary (Dynamic Catalog Aggregations)
```

---

## 2. Environment Configuration

Copy `.env.example` to `.env` in the `backend/` directory:

```bash
cp backend/.env.example backend/.env
```

| Variable | Required | Description |
| :--- | :--- | :--- |
| `DATABASE_URL` | Yes (for storage) | PostgreSQL+PostGIS connection string: `postgresql+psycopg://postgres:postgrespassword@localhost:5432/agnisense` |
| `FIRMS_MAP_KEY` | Yes (for live feed) | Free NASA FIRMS Map Key from https://firms.modaps.eosdis.nasa.gov/api/map_key/ |
| `FIRMS_SOURCE` | No | Sensor instrument feed (default: `VIIRS_NOAA20_NRT`) |
| `FIRMS_BASE_URL` | No | FIRMS API base endpoint (default: `https://firms.modaps.eosdis.nasa.gov`) |
| `CORS_ORIGINS` | No | Comma-separated allowed frontend origins (default: `http://localhost:5173,http://127.0.0.1:5173`) |

---

## 3. Local Setup & Running

### A. Run Database with Docker Compose (Recommended)

```bash
docker compose up -d db
```

### B. Run Database without Docker
Install PostgreSQL 15+ and run:
```sql
CREATE DATABASE agnisense;
\c agnisense
CREATE EXTENSION postgis;
```

### C. Install Dependencies & Run FastAPI

```bash
# Using Python virtual environment
python -m venv backend/venv
backend/venv/Scripts/activate     # Windows
# or source backend/venv/bin/activate (Linux/Mac)

pip install -r backend/requirements.txt

# Start FastAPI development server
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Interactive Swagger documentation will be available at:
`http://127.0.0.1:8000/docs`

---

## 4. Running FIRMS Ingestion CLI

To ingest active thermal detections into PostGIS:

```bash
python backend/scripts/ingest_firms.py
```

The script performs:
1. Database connectivity and PostGIS check
2. NASA FIRMS API authentication check
3. Active fire observation fetch for target industrial corridor (Gujarat/Dahej)
4. Row normalization, UTC datetime calculation, and coordinate validation
5. Deterministic deduplication against existing database records
6. Spatial Point geometry insertion into PostGIS

---

## 5. Running Automated Unit Tests

```bash
backend/venv/Scripts/pytest backend/tests -v
```

All 8 test cases run against self-contained synthetic test fixtures without calling the live NASA FIRMS API.
