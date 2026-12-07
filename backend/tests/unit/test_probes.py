from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import create_engine

from app.core.probes import database_is_reachable, redis_is_reachable


class FakeRedis:
    def __init__(self, *, up: bool) -> None:
        self.up = up

    def ping(self) -> bool:
        if not self.up:
            raise RedisConnectionError("down")
        return True


def test_database_probe_succeeds_on_working_engine() -> None:
    assert database_is_reachable(create_engine("sqlite://")) is True


def test_database_probe_fails_on_unreachable_engine() -> None:
    engine = create_engine("sqlite:////nonexistent-dir/db.sqlite")
    assert database_is_reachable(engine) is False


def test_redis_probe_reports_up_and_down() -> None:
    assert redis_is_reachable(FakeRedis(up=True)) is True  # type: ignore[arg-type]
    assert redis_is_reachable(FakeRedis(up=False)) is False  # type: ignore[arg-type]
