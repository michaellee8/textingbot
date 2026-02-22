"""Tests for the JWT authentication flow.

Covers temp token generation, exchange for JWT tokens, token rejection
(used/expired), protected endpoint access, and refresh token flow.
"""

import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from textingbot.main import app


@pytest.fixture()
def client():
    """Create a test client with lifespan (DB initialized)."""
    with TestClient(app) as c:
        yield c


def test_create_temp_token(client):
    """POST /auth/temp-token returns 200 with token and URL."""
    response = client.post("/api/v1/auth/temp-token")
    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    assert "url" in data
    assert "expires_at" in data
    assert "exchange?token=" in data["url"]


def test_exchange_valid_token(client):
    """Create temp token, exchange it, get access + refresh tokens."""
    # Create temp token
    temp_resp = client.post("/api/v1/auth/temp-token")
    assert temp_resp.status_code == 200
    temp_token = temp_resp.json()["token"]

    # Exchange for JWT pair
    exchange_resp = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    assert exchange_resp.status_code == 200
    data = exchange_resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_exchange_used_token_rejected(client):
    """Exchange same temp token twice, second returns 401."""
    # Create and exchange once
    temp_resp = client.post("/api/v1/auth/temp-token")
    temp_token = temp_resp.json()["token"]
    first_exchange = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    assert first_exchange.status_code == 200

    # Try to exchange again
    second_exchange = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    assert second_exchange.status_code == 401
    assert "already used" in second_exchange.json()["detail"]


def test_exchange_expired_token_rejected(client):
    """Create token with past expiry via direct DB insert, exchange returns 401."""
    from textingbot.db.queries import insert_temp_token

    db = client.app.state.db
    expired_token = secrets.token_urlsafe(32)
    past_time = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    insert_temp_token(db, expired_token, past_time)

    response = client.post(
        "/api/v1/auth/exchange", params={"token": expired_token}
    )
    assert response.status_code == 401
    assert "expired" in response.json()["detail"]


def test_exchange_invalid_token_rejected(client):
    """Exchange with a non-existent token returns 401."""
    response = client.post(
        "/api/v1/auth/exchange", params={"token": "nonexistent_token_12345"}
    )
    assert response.status_code == 401


def test_protected_endpoint_without_token(client):
    """GET /auth/me without Authorization header returns 401."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_protected_endpoint_with_valid_token(client):
    """Create temp token, exchange, use access token on GET /auth/me, returns 200."""
    # Create temp token
    temp_resp = client.post("/api/v1/auth/temp-token")
    temp_token = temp_resp.json()["token"]

    # Exchange for JWT pair
    exchange_resp = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    access_token = exchange_resp.json()["access_token"]

    # Access protected endpoint
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    data = me_resp.json()
    assert data["user"] == "authenticated"
    assert data["sub"] == "local_user"


def test_refresh_token_flow(client):
    """Exchange temp token, use refresh to get new access, use new access on protected endpoint."""
    # Create and exchange temp token
    temp_resp = client.post("/api/v1/auth/temp-token")
    temp_token = temp_resp.json()["token"]

    exchange_resp = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    tokens = exchange_resp.json()
    refresh_token = tokens["refresh_token"]

    # Use refresh token to get new access token
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()
    assert "access_token" in new_tokens
    assert new_tokens["refresh_token"] == refresh_token  # Same refresh token returned

    # Use new access token on protected endpoint
    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["sub"] == "local_user"
