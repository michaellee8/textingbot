"""Tests for the health check endpoint."""

from fastapi.testclient import TestClient

from textingbot.main import app


client = TestClient(app)


def test_health_endpoint():
    """GET /api/v1/health returns 200 with status ok."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.1.0"


def test_health_no_auth_required():
    """Health endpoint does not require authentication headers."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    # Explicitly verify no Authorization header was needed
    assert "Authorization" not in response.request.headers
