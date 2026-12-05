import pytest

from app import create_app
from ratelimit import RateLimiter


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def app(db_path):
    # Each test gets its own empty database and a fresh rate limiter.
    return create_app(db_path=db_path, limiter=RateLimiter())


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def good_reading():
    return {"zone_id": "library", "download_mbps": 25.5, "latency_ms": 40,
            "network_type": "wifi", "source": "manual", "consent": True}
