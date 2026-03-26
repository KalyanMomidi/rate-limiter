import pytest
from unittest.mock import AsyncMock
from src.algorithms.sliding_window import SlidingWindowRateLimiter


@pytest.fixture
def redis_mock():
    return AsyncMock()


@pytest.mark.asyncio
async def test_allows_first_request(redis_mock):
    redis_mock.eval = AsyncMock(return_value=0)  # 0 requests before this one
    limiter = SlidingWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is True
    assert result.remaining == 9  # limit - count - 1 = 10 - 0 - 1
    assert result.retry_after is None
    assert result.algorithm == "sliding_window"


@pytest.mark.asyncio
async def test_allows_request_just_under_limit(redis_mock):
    redis_mock.eval = AsyncMock(return_value=9)  # 9 existing, this is the 10th
    limiter = SlidingWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is True
    assert result.remaining == 0


@pytest.mark.asyncio
async def test_blocks_at_limit(redis_mock):
    redis_mock.eval = AsyncMock(return_value=10)  # already at limit
    limiter = SlidingWindowRateLimiter(redis_mock, limit=10, window_seconds=60)
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after is not None


@pytest.mark.asyncio
async def test_uses_correct_key_prefix(redis_mock):
    redis_mock.eval = AsyncMock(return_value=0)
    limiter = SlidingWindowRateLimiter(redis_mock, limit=5, window_seconds=60)
    await limiter.is_allowed("client_y", "api/search")

    call_args = redis_mock.eval.call_args
    key_used = call_args[0][2]
    assert key_used.startswith("rate_limit:sliding:")
    assert "client_y" in key_used
    assert "api/search" in key_used
