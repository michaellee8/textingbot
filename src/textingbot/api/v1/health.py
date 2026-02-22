"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Return basic health status. No authentication required."""
    return {"status": "ok", "version": "0.1.0"}
