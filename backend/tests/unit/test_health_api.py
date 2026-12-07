from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.core.config import Settings
from app.core.db import get_engine
from app.main import create_app
from app.workers.queue import get_redis
from tests.unit.test_probes import FakeRedis


@pytest.fixture
def client_factory(settings: Settings) -> Callable[..., TestClient]:
    def make(*, redis_up: bool) -> TestClient:
        app = create_app(settings)
        app.dependency_overrides[get_engine] = lambda: create_engine("sqlite://")
        app.dependency_overrides[get_redis] = lambda: FakeRedis(up=redis_up)
        return TestClient(app)

    return make


def test_live_is_always_ok(client_factory) -> None:
    response = client_factory(redis_up=False).get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_all_dependencies_are_up(client_factory) -> None:
    response = client_factory(redis_up=True).get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": True, "redis": True}}


def test_ready_is_503_when_a_dependency_is_down(client_factory) -> None:
    response = client_factory(redis_up=False).get("/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["checks"]["redis"] is False
