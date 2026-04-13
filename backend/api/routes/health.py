"""Health check endpoint."""
from datetime import datetime, timezone

from fastapi import APIRouter, Request

from backend.config import settings

router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> dict:
    """Return service status."""
    return {
        "status": "healthy",
        "service": "Home Bar",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "local_ip": settings.LOCAL_IP,
    }
