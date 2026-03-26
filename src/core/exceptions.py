class RateLimiterException(Exception):
    """Base exception for all rate limiter errors."""
    pass


class RedisConnectionError(RateLimiterException):
    """Raised when the app cannot connect to Redis."""
    pass


class InvalidAlgorithmError(RateLimiterException):
    """Raised when an unsupported algorithm name is requested."""
    pass


class RuleNotFoundError(RateLimiterException):
    """Raised when no matching rule exists for a client/resource combination."""
    pass


class ConfigurationError(RateLimiterException):
    """Raised when rules.yaml contains invalid configuration."""
    pass
