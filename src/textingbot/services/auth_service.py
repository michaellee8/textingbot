"""JWT creation/verification and temp token management.

Handles all auth logic: JWT lifecycle, temp token generation, and temp-to-JWT exchange.
"""

import secrets
from datetime import datetime, timedelta, timezone

import jwt

from textingbot.config import settings
from textingbot.db.queries import insert_temp_token, mark_temp_token_used, read_query


def create_jwt(subject: str, token_type: str = "access") -> str:
    """Create a JWT token with HS256 signing.

    Args:
        subject: The subject claim (user identifier).
        token_type: Token type claim ("access" or "refresh").

    Returns:
        Encoded JWT string.
    """
    payload = {
        "sub": subject,
        "type": token_type,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def verify_jwt(token: str) -> dict:
    """Decode and verify a JWT token.

    Args:
        token: The JWT string to verify.

    Returns:
        Decoded payload dictionary.

    Raises:
        ValueError: If token is invalid, expired, or malformed.
    """
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm]
        )
        return payload
    except jwt.PyJWTError as e:
        raise ValueError(f"Invalid token: {e}")


def create_temp_token(conn) -> tuple[str, datetime]:
    """Generate a single-use temp token with 5-minute expiry.

    Args:
        conn: Database connection.

    Returns:
        Tuple of (token_string, expiry_datetime).
    """
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    expires_at_str = expires_at.isoformat()

    insert_temp_token(conn, token, expires_at_str)

    return token, expires_at


def exchange_temp_token(conn, temp_token: str) -> dict:
    """Exchange a temp token for JWT access and refresh tokens.

    Looks up the token, verifies it hasn't been used and hasn't expired,
    marks it as used, then returns JWT tokens.

    Args:
        conn: Database connection.
        temp_token: The temp token string to exchange.

    Returns:
        Dict with access_token, refresh_token, and token_type.

    Raises:
        ValueError: If token is invalid, expired, or already used.
    """
    rows = read_query(
        conn,
        "SELECT id, token, expires_at, used FROM temp_tokens WHERE token = ?",
        (temp_token,),
    )

    if not rows:
        raise ValueError("Invalid temp token")

    row = rows[0]
    token_id = row[0]
    expires_at_str = row[2]
    used = row[3]

    if used:
        raise ValueError("Temp token already used")

    # Parse expiry and compare with current UTC time
    expires_at = datetime.fromisoformat(expires_at_str)
    # Ensure timezone-aware comparison
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > expires_at:
        raise ValueError("Temp token expired")

    # Mark as used
    mark_temp_token_used(conn, token_id)

    # Generate JWT pair
    subject = "local_user"
    access_token = create_jwt(subject, token_type="access")
    refresh_token = create_jwt(subject, token_type="refresh")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
