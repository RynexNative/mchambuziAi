"""Small dependency probes used by the readiness endpoint."""

import logging

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


def database_is_reachable(engine: Engine) -> bool:
    """Return True if the database answers a trivial query."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Database probe failed", exc_info=True)
        return False
    return True


def redis_is_reachable(redis: Redis) -> bool:
    """Return True if Redis answers PING."""
    try:
        return bool(redis.ping())
    except RedisError:
        logger.warning("Redis probe failed", exc_info=True)
        return False
