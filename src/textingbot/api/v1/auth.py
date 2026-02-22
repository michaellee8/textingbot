"""Authentication endpoints: temp token generation, token exchange, refresh, and user info."""

from fastapi import APIRouter, Depends, HTTPException, status

from textingbot.api.deps import get_current_user, get_db
from textingbot.config import settings
from textingbot.models.auth import RefreshTokenRequest, TempTokenResponse, TokenResponse
from textingbot.services.auth_service import (
    create_jwt,
    create_temp_token,
    exchange_temp_token,
    verify_jwt,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/temp-token", response_model=TempTokenResponse)
async def generate_temp_token(db=Depends(get_db)):
    """Generate a single-use temp token for auth flow.

    Called by the system tray app internally. In production,
    this should be restricted to localhost connections only.
    """
    token, expires_at = create_temp_token(db)
    url = f"http://{settings.host}:{settings.port}/api/v1/auth/exchange?token={token}"

    return TempTokenResponse(
        token=token,
        url=url,
        expires_at=expires_at.isoformat(),
    )


@router.post("/exchange", response_model=TokenResponse)
async def exchange_token(token: str, db=Depends(get_db)):
    """Exchange a temp token for JWT access and refresh tokens.

    Args:
        token: The temp token to exchange (query parameter).
    """
    try:
        result = exchange_temp_token(db, token)
        return TokenResponse(**result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshTokenRequest):
    """Exchange a valid refresh token for a new access token.

    Args:
        body: Request body containing the refresh_token JWT string.
    """
    try:
        payload = verify_jwt(body.refresh_token)
        if payload.get("type") != "refresh":
            raise ValueError("Not a refresh token")

        subject = payload["sub"]
        new_access_token = create_jwt(subject, token_type="access")

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=body.refresh_token,
            token_type="bearer",
        )
    except (ValueError, KeyError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid refresh token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/me")
async def get_me(current_user: str = Depends(get_current_user)):
    """Return authenticated user info. Protected by JWT auth."""
    return {"user": "authenticated", "sub": current_user}
