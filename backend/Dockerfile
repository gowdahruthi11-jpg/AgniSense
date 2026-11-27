# ===================================================================
# AgniSense AI — Backend & ML Inference Service Dockerfile
# Production-ready Python 3.11 container with XGBoost and TreeSHAP
# ===================================================================

FROM python:3.11-slim

WORKDIR /app

# Install minimal OS dependencies required for geospatial binaries and healthchecks
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    g++ \
    libgdal-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code, trained ML models, and reference data
COPY app/ ./app/
COPY models/ ./models/
COPY data/ ./data/

# Environment variables defaults
ENV PYTHONUNBUFFERED=1 \
    PORT=8000

EXPOSE 8000

# Health check to verify FastAPI runtime and ML model availability
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/ml/health || exit 1

# Start Uvicorn application server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
