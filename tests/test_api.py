import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock, MagicMock
from src.main import app
from src.algorithms.base import RateLimitResult


ALLOWED_RESULT = RateLimitResult(
    allowed=True, limit=100, remaining=99,
    reset_at=9999999999, retry_after=None, algorithm="sliding_window"
)

BLOCKED_RESULT = RateLimitResult(
    allowed=False, limit=100, remaining=0,
    reset_at=9999999999, retry_after=30, algorithm="sliding_window"
)


@pytest.fixture
def mock_limiter_allowed():
    mock = MagicMock()
    mock.is_allowed = AsyncMock(return_value=ALLOWED_RESULT)
    return mock


@pytest.fixture
def mock_limiter_blocked():
    mock = MagicMock()
    mock.is_allowed = AsyncMock(return_value=BLOCKED_RESULT)
    return mock


@pytest.mark.asyncio
async def test_check_rate_limit_allowed(mock_limiter_allowed):
    with patch("src.api.routes.SlidingWindowRateLimiter", return_value=mock_limiter_allowed), \
         patch("src.api.routes.get_redis_client", return_value=AsyncMock()):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/v1/ratelimit/check", json={
                "client_id": "user_123",
                "resource": "api/payments",
                "algorithm": "sliding_window"
            })

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is True
    assert data["remaining"] == 99
    assert data["retry_after"] is None


@pytest.mark.asyncio
async def test_check_rate_limit_blocked(mock_limiter_blocked):
    with patch("src.api.routes.SlidingWindowRateLimiter", return_value=mock_limiter_blocked), \
         patch("src.api.routes.get_redis_client", return_value=AsyncMock()):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/v1/ratelimit/check", json={
                "client_id": "user_123",
                "resource": "api/payments",
                "algorithm": "sliding_window"
            })

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is False
    assert data["remaining"] == 0
    assert data["retry_after"] == 30


@pytest.mark.asyncio
async def test_check_rate_limit_invalid_algorithm():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/ratelimit/check", json={
            "client_id": "user_123",
            "resource": "api/payments",
            "algorithm": "not_a_real_algorithm"
        })

    assert response.status_code == 422  # pydantic validation error


@pytest.mark.asyncio
async def test_check_rate_limit_missing_fields():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post("/api/v1/ratelimit/check", json={})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_rules_returns_default_and_rules():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/rules")

    assert response.status_code == 200
    data = response.json()
    assert "default" in data
    assert "rules" in data
    assert isinstance(data["rules"], list)


@pytest.mark.asyncio
async def test_metrics_endpoint_returns_prometheus_format():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/metrics")

    assert response.status_code == 200
    assert "rate_limit_requests_total" in response.text
