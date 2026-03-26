import pytest
from unittest.mock import AsyncMock
from src.algorithms.fixed_window import FixedWindowRateLimiter


@pytest.fixture
def redis_mock():
    return AsyncMock()


@pytest.mark.asyncio
async def test_allows_first_request(redis_mock):
    redis_mock.eval = AsyncMock(return_value=1)
    limiter = FixedWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is True
    assert result.remaining == 9
    assert result.retry_after is None
    assert result.algorithm == "fixed_window"


@pytest.mark.asyncio
async def test_allows_request_at_limit(redis_mock):
    redis_mock.eval = AsyncMock(return_value=10)
    limiter = FixedWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is True
    assert result.remaining == 0


@pytest.mark.asyncio
async def test_blocks_request_over_limit(redis_mock):
    redis_mock.eval = AsyncMock(return_value=11)
    limiter = FixedWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after is not None
    assert result.retry_after > 0


@pytest.mark.asyncio
async def test_uses_correct_key_prefix(redis_mock):
    redis_mock.eval = AsyncMock(return_value=1)
    limiter = FixedWindowRateLimiter(redis_mock, limit=5, window_seconds=60)
    await limiter.is_allowed("client_x", "api/data")

    call_args = redis_mock.eval.call_args
    key_used = call_args[0][2]  # KEYS[1] is the 3rd positional arg
    assert key_used.startswith("rate_limit:fixed:")
    assert "client_x" in key_used
    assert "api/data" in key_used
