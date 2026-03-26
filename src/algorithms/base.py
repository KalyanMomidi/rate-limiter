from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class RateLimitResult:
    allowed:bool
    limit: int
    remaining: int
    reset_at: int
    retry_after: int | None
    algorithm: str

class BaseRateLimiter(ABC):

    def __init__(self, redis_client, limit: int, window_seconds:int):
        self.redis = redis_client
        self.limit = limit
        self.window_seconds = window_seconds

    @abstractmethod
    async def is_allowed(
        self,
        client_id: str,
        resource: str,

    ) -> RateLimitResult:
        pass
    def _build_key(self, client_id: str, resource: str) -> str:
        return f"rate_limit:{client_id}:{resource}"
    
    




