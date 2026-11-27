"""
Test Suite: Health Endpoint (Case A)
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    """Verifies that GET /api/v1/health returns status 'ok' and structured health payload."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "agnisense-api"
    assert "database" in data
    assert "firms" in data
    assert "configured" in data["firms"]


def test_root_index():
    """Verifies GET / index returns documentation paths."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["documentation"] == "/docs"
    assert data["health"] == "/api/v1/health"
