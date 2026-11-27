# AgniSense AI — Production Deployment Guide

This guide details how to build, configure, deploy, and monitor the full **AgniSense AI** stack (PostGIS database, FastAPI ML inference engine, and Nginx React frontend) using **Docker Compose**.

---

## 1. Architecture Overview

```
                      INTERNET / USER
                            │
                            ▼
                   [ Port 80 / 443 ]
             Nginx Alpine (Frontend & Reverse Proxy)
              ├── Static Assets (SPA Dashboard)
              └── /api/ ───► FastAPI Backend [ Port 8000 ]
                                   │
                                   ├── XGBoost 3.4.1 & TreeSHAP Engine
                                   └── PostGIS 16-3.4 [ Port 5432 ]
```

- **Frontend Container (`agnisense_frontend`)**: Serves the compiled React 19 + TypeScript + Leaflet bundle and proxies `/api/*` to the backend.
- **Backend Container (`agnisense_backend`)**: Runs FastAPI with Uvicorn, pre-loaded with binary & multiclass XGBoost models, TreeSHAP explainer, deterministic risk/anomaly engines, and ESA WorldCover/Sentinel-2 integration.
- **Database Container (`agnisense_postgis`)**: High-performance PostgreSQL 16 + PostGIS 3.4 spatial database with persistent volume storage.

---

## 2. Prerequisites

Ensure your host machine or VPS (Ubuntu, Debian, macOS, or Windows Server) has:
- [Docker Engine](https://docs.docker.com/engine/install/) (v24.0+)
- [Docker Compose](https://docs.docker.com/compose/install/) (v2.20+)

---

## 3. Quick Start (1-Command Deployment)

### Step 1: Clone & Navigate
```bash
git clone <repository_url>
cd Hrit
```

### Step 2: Configure Environment
Copy the production environment template:
```bash
cp .env.production.example .env
```
Edit `.env` and set:
- `POSTGRES_PASSWORD`: Choose a strong password.
- `FIRMS_MAP_KEY`: Your free NASA FIRMS key from [NASA FIRMS API Map Key](https://firms.modaps.eosdis.nasa.gov/api/map_key/).

### Step 3: Build & Launch Stack
```bash
docker compose up -d --build
```

### Step 4: Verify Running Services
```bash
docker compose ps
```
All 3 containers (`agnisense_frontend`, `agnisense_backend`, `agnisense_postgis`) should show `healthy` status.

---

## 4. Endpoints & Access

| Service | Address | Description |
| :--- | :--- | :--- |
| **Command Center UI** | `http://<your-host-or-ip>/` | Interactive tactical geospatial dashboard |
| **Backend REST API** | `http://<your-host-or-ip>/api/v1` | Reverse-proxied via Nginx |
| **Interactive Docs (Swagger)** | `http://<your-host-or-ip>:8000/docs` | FastAPI Swagger documentation |
| **ML Health Check** | `http://<your-host-or-ip>/api/v1/ml/health` | Model status & artifact verification |

---

## 5. Operations & Ingestion

### Run FIRMS Live Ingestion
To ingest current active fires into PostGIS inside the running backend container:
```bash
docker compose exec backend python scripts/ingest_firms.py
```

### Inspect Container Logs
```bash
# View all logs in real time
docker compose logs -f

# View backend ML logs only
docker compose logs -f backend

# View frontend / Nginx logs only
docker compose logs -f frontend
```

### Restart or Stop the Stack
```bash
# Restart without rebuilding
docker compose restart

# Stop all containers (data in PostgreSQL volume is preserved)
docker compose down

# Stop and delete database volumes (CLEARS ALL STORED DATA)
docker compose down -v
```

---

## 6. Production HTTPS / SSL Setup

For production public domains, place a reverse proxy with automated SSL (such as **Caddy** or **Certbot / Nginx Proxy Manager**) in front of port 80:

### Quick Caddy Example (`Caddyfile`):
```caddy
yourdomain.com {
    reverse_proxy localhost:80
}
```
Caddy will automatically issue and renew Let's Encrypt TLS certificates.
