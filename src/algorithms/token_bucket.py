import time
from src.algorithms.base import BaseRateLimiter, RateLimitResult

class TokenBucketRateLimiter(BaseRateLimiter):
    def __init__(self, redis_client, limit: int, window_seconds: int, refill_rate: int, capacity:int):
        super().__init__(redis_client, limit, window_seconds)
        self.refill_rate = refill_rate
        self.capacity = capacity


    async def is_allowed(
            self, 
            client_id: str, 
            resource: str
    ) -> RateLimitResult:
        key = f"rate_limit:token:{client_id}:{resource}"
        now = int(time.time())

        lua_script = """
        local key = KEYS[1]
        local capacity = tonumber(ARGV[1])
        local refill_rate = tonumber(ARGV[2])
        local now = tonumber(ARGV[3])
        local window = tonumber(ARGV[4])

        local tokens = tonumber(redis.call('HGET', key, 'tokens'))
        local last_refill = tonumber(redis.call('HGET', key, 'last_refill'))
        if tokens == nil then
            tokens = capacity
            last_refill = now
        end
        local elapsed = now - last_refill
        local new_tokens = math.floor(elapsed * refill_rate)
        tokens = math.min(capacity, tokens + new_tokens)
        if tokens >= 1 then
           tokens = tokens - 1
           redis.call('HSET', key, 'tokens', tokens, 'last_refill', now)
           redis.call('EXPIRE', key, window)
           return 1
        else
            redis.call('HSET', key, 'tokens', tokens, 'last_refill', now)
        return 0
        end
        

        
        """
        result = await self.redis.eval(
            lua_script, 1, key, self.capacity,self.refill_rate, now, self.window_seconds)
        
        if result == 1:
            return RateLimitResult(
                allowed= True,
                limit=self.capacity,
                remaining=0,
                reset_at=now + self.window_seconds,
                retry_after=None,
                algorithm="token_bucket"
            )
        return RateLimitResult(
            allowed=False,
            limit=self.capacity,
            remaining=0,
            reset_at = now + self.window_seconds,
            retry_after=1,
            algorithm="token_bucket"
        )
    


    






    


        


