"""Pydantic models for authentication endpoints."""

from pydantic import BaseModel


class TokenResponse(BaseModel):
    """Response containing JWT access and refresh tokens."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TempTokenRequest(BaseModel):
    """Request body for temp token creation (empty body)."""

    pass


class RefreshTokenRequest(BaseModel):
    """Request body for token refresh."""

    refresh_token: str


class TempTokenResponse(BaseModel):
    """Response containing a temporary auth token and exchange URL."""

    token: str
    url: str
    expires_at: str
