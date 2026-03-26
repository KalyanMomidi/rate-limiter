import time
from src.algorithms.base import BaseRateLimiter, RateLimitResult

class SlidingWindowRateLimiter(BaseRateLimiter):
    async def is_allowed(
            self, 
            client_id: str, 
            resource: str
    ) -> RateLimitResult:
        key = f"rate_limit:sliding:{client_id}:{resource}"
        now = int(time.time())
        window_start = now - self.window_seconds
        reset_at = now + self.window_seconds

        lua_script = """
        local key = KEYS[1]
        local limit = tonumber(ARGV[1])
        local window_start = tonumber(ARGV[2])
        local now = tonumber(ARGV[3])
        local window = tonumber(ARGV[4])

        redis.call('ZREMRANGEBYSCORE', key, 0, window_start)
        local count = redis.call('ZCARD', key)

        if count < limit then
            local t = redis.call('TIME')
            local unique = t[1] .. '.' .. t[2]
            redis.call('ZADD', key, now, unique)
            redis.call('EXPIRE', key, window)
        end

        return count
        """

        count = await self.redis.eval(
            lua_script, 1, key, self.limit, window_start, now , self.window_seconds
        )

        if count < self.limit:
            return RateLimitResult(
                allowed= True,
                limit=self.limit,
                remaining=self.limit - count - 1,
                reset_at=reset_at,
                retry_after=None,
                algorithm="sliding_window"
            
            )
        
        return RateLimitResult(
            allowed=False,
            limit=self.limit,
            remaining=0,
            reset_at=reset_at,
            retry_after=reset_at - now,
            algorithm="sliding_window"
        )  



        




        



    




        
    
        
        
