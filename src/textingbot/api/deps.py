"""Dependency injection for FastAPI endpoints.

Provides database connection and authentication dependencies.
"""

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from textingbot.services.auth_service import verify_jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_db(request: Request):
    """Get the database connection from app state."""
    return request.app.state.db


def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """Verify JWT token and return the user subject claim.

    Raises:
        HTTPException: 401 if token is invalid or missing.
    """
    try:
        payload = verify_jwt(token)
        return payload["sub"]
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
