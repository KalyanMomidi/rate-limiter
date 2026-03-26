import time
from src.algorithms.base import BaseRateLimiter, RateLimitResult


class FixedWindowRateLimiter(BaseRateLimiter):
    async def is_allowed(
            self,
            client_id: str,
            resource: str
    ) -> RateLimitResult:
        key = f"rate_limit:fixed:{client_id}:{resource}"
        now = int(time.time())
        window_start = ( now // self.window_seconds) * self.window_seconds
        reset_at = window_start + self.window_seconds

        lua_script = """
        local key = KEYS[1]
        local limit = tonumber(ARGV[1])
        local window = tonumber(ARGV[2])

        local count = redis.call('INCR', key)
        if count == 1 then
             redis.call('EXPIRE', key, window)
        end
        return count
        """

        count = await self.redis.eval(
            lua_script, 1, key, self.limit, self.window_seconds
        )

        if count <= self.limit:
            return RateLimitResult(
                allowed= True,
                limit=self.limit,
                remaining=self.limit - count,
                reset_at=reset_at,
                retry_after=None,
                algorithm="fixed_window"
            
            )
        
        return RateLimitResult(
            allowed=False,
            limit=self.limit,
            remaining=0,
            reset_at=reset_at,
            retry_after=reset_at - now,
            algorithm="fixed_window"
        )  





