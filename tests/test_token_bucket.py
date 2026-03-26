import pytest
from unittest.mock import AsyncMock
from src.algorithms.token_bucket import TokenBucketRateLimiter


@pytest.fixture
def redis_mock():
    return AsyncMock()


@pytest.mark.asyncio
async def test_allows_when_tokens_available(redis_mock):
    redis_mock.eval = AsyncMock(return_value=1)  # 1 = allowed
    limiter = TokenBucketRateLimiter(
        redis_mock, limit=100, window_seconds=60, refill_rate=10, capacity=100
    )
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is True
    assert result.retry_after is None
    assert result.algorithm == "token_bucket"


@pytest.mark.asyncio
async def test_blocks_when_bucket_empty(redis_mock):
    redis_mock.eval = AsyncMock(return_value=0)  # 0 = blocked
    limiter = TokenBucketRateLimiter(
        redis_mock, limit=100, window_seconds=60, refill_rate=10, capacity=100
    )
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after is not None


@pytest.mark.asyncio
async def test_uses_capacity_as_limit(redis_mock):
    redis_mock.eval = AsyncMock(return_value=1)
    limiter = TokenBucketRateLimiter(
        redis_mock, limit=100, window_seconds=60, refill_rate=10, capacity=200
    )
    result = await limiter.is_allowed("user_1", "api/test")

    assert result.limit == 200  # capacity, not limit


@pytest.mark.asyncio
async def test_uses_correct_key_prefix(redis_mock):
    redis_mock.eval = AsyncMock(return_value=1)
    limiter = TokenBucketRateLimiter(
        redis_mock, limit=50, window_seconds=60, refill_rate=5, capacity=50
    )
    await limiter.is_allowed("client_z", "api/upload")

    call_args = redis_mock.eval.call_args
    key_used = call_args[0][2]
    assert key_used.startswith("rate_limit:token:")
    assert "client_z" in key_used
    assert "api/upload" in key_used
