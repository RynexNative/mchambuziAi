"""Redis connection and job queues."""

from functools import lru_cache

from redis import Redis
from rq import Queue

from app.core.config import get_settings

ANALYSIS_QUEUE = "analyses"
INGESTION_QUEUE = "ingestion"


@lru_cache
def get_redis() -> Redis:
    """Return the process-wide Redis connection."""
    return Redis.from_url(get_settings().redis_url)


def get_queue(name: str = ANALYSIS_QUEUE) -> Queue:
    """Return the named job queue."""
    return Queue(name, connection=get_redis())
