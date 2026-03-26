import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock
from src.main import app


@pytest.mark.asyncio
async def test_health_check_redis_connected():
    """
    Test that /health returns 200 when Redis is connected.
    We mock the Redis check so this test does not need a real Redis instance.
    """
    # patch replaces check_redis_connection with a fake that always returns True
    with patch("src.api.routes.check_redis_connection", new_callable=AsyncMock) as mock_redis:
        mock_redis.return_value = True

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["redis"] == "connected"


@pytest.mark.asyncio
async def test_health_check_redis_disconnected():
    """
    Test that /health returns 503 when Redis is NOT connected.
    Critical test — verifies the service correctly reports unhealthy state.
    """
    with patch("src.api.routes.check_redis_connection", new_callable=AsyncMock) as mock_redis:
        mock_redis.return_value = False

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/health")

    assert response.status_code == 503


@pytest.mark.asyncio
async def test_root_endpoint():
    """Test that the root endpoint returns service information."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Distributed Rate Limiter"
    assert "docs" in data
