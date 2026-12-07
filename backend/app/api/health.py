"""Liveness and readiness endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from redis import Redis
from sqlalchemy import Engine

from app.core.db import get_engine
from app.core.probes import database_is_reachable, redis_is_reachable
from app.schemas.health import LivenessStatus, ReadinessStatus
from app.workers.queue import get_redis

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> LivenessStatus:
    """The process is up and serving requests."""
    return LivenessStatus()


@router.get("/ready")
def ready(
    response: Response,
    engine: Annotated[Engine, Depends(get_engine)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> ReadinessStatus:
    """The API can reach every service it depends on."""
    checks = {"database": database_is_reachable(engine), "redis": redis_is_reachable(redis)}
    healthy = all(checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessStatus(status="ok" if healthy else "degraded", checks=checks)
