from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from src.api.schemas import HealthResponse, RateLimitRequest, RateLimitResponse
from src.core.redis_client import check_redis_connection, get_redis_client
from src.core.config import settings
from src.core.metrics import record_decision, get_metrics
from src.rules.rule_engine import RuleEngine
from src.algorithms.fixed_window import FixedWindowRateLimiter
from src.algorithms.sliding_window import SlidingWindowRateLimiter
from src.algorithms.token_bucket import TokenBucketRateLimiter
from pathlib import Path

router = APIRouter()
health_router = APIRouter()

rule_engine = RuleEngine(config_path=Path("config/rules.yaml"))


@health_router.get("/health", response_model=HealthResponse)
async def health_check():
    redis_status = await check_redis_connection()
    if not redis_status:
        raise HTTPException(status_code=503, detail="Redis connection failed")
    return HealthResponse(status="ok", redis="connected", environment=settings.environment)


@router.post("/ratelimit/check", response_model=RateLimitResponse)
async def check_rate_limit(request: RateLimitRequest):
    rule = rule_engine.get_rule(request.client_id, request.resource)
    algorithm = request.algorithm or rule.algorithm
    redis_client = get_redis_client()

    if algorithm == "fixed_window":
        limiter = FixedWindowRateLimiter(redis_client, rule.limit, rule.window_seconds)
    elif algorithm == "sliding_window":
        limiter = SlidingWindowRateLimiter(redis_client, rule.limit, rule.window_seconds)
    elif algorithm == "token_bucket":
        limiter = TokenBucketRateLimiter(
            redis_client, rule.limit, rule.window_seconds,
            refill_rate=rule.refill_rate or 10,
            capacity=rule.burst_capacity or rule.limit
        )
    else:
        raise HTTPException(status_code=400, detail=f"Unknown algorithm: {algorithm}")

    result = await limiter.is_allowed(request.client_id, request.resource)
    record_decision(result.algorithm, result.allowed)

    return RateLimitResponse(
        allowed=result.allowed,
        limit=result.limit,
        remaining=result.remaining,
        reset_at=result.reset_at,
        retry_after=result.retry_after,
        algorithm=result.algorithm
    )


@router.get("/rules")
async def list_rules():
    return rule_engine.list_rules()


@health_router.get("/metrics")
async def metrics():
    data, content_type = get_metrics()
    return Response(content=data, media_type=content_type)
