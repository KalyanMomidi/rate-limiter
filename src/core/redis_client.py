import redis.asyncio as redis
from src.core.config import settings


# The connection pool — created once, shared across all requests
_redis_pool: redis.ConnectionPool | None = None


def get_redis_pool() -> redis.ConnectionPool:
    """
    Creates a Redis connection pool on first call.
    Returns the same pool on every subsequent call.
    This is the singleton pattern for connection management.
    """
    global _redis_pool

    if _redis_pool is None:
        _redis_pool = redis.ConnectionPool(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password if settings.redis_password else None,
            db=settings.redis_db,
            # Max connections in the pool
            max_connections=50,
            # Decode bytes to strings automatically
            decode_responses=True,
        )

    return _redis_pool


def get_redis_client() -> redis.Redis:
    """
    Returns a Redis client that uses the shared connection pool.
    Call this anywhere you need to talk to Redis.
    """
    return redis.Redis(connection_pool=get_redis_pool())


async def check_redis_connection() -> bool:
    """
    Sends a PING to Redis to verify the connection is alive.
    Used by the health check endpoint.
    Returns True if Redis responds, False if it does not.
    """
    try:
        client = get_redis_client()
        response = await client.ping()
        return response is True
    except Exception:
        return False


async def close_redis_pool() -> None:
    """
    Gracefully closes all connections in the pool.
    Called when the application shuts down.
    """
    global _redis_pool
    if _redis_pool is not None:
        await _redis_pool.aclose()
        _redis_pool = None
