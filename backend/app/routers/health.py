"""Health-check endpoint for the AskNova API."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Return the service health status and version."""
    return {"status": "healthy", "version": "1.0.0"}
