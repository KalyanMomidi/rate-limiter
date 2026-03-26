from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from enum import Enum


class AlgorithmType(str, Enum):
    """
    The three supported rate limiting algorithms.
    Using an Enum means only these exact values are accepted.
    Any other value triggers an automatic validation error.
    """
    FIXED_WINDOW = "fixed_window"
    SLIDING_WINDOW = "sliding_window"
    TOKEN_BUCKET = "token_bucket"


class RateLimitRequest(BaseModel):
    """
    Shape of the request body for POST /api/v1/ratelimit/check
    Every field is validated automatically before your code runs.
    """
    # Who is making the request (user ID, API key, service name)
    client_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Unique identifier for the client making the request"
    )
    # What resource they are accessing
    resource: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="The resource or endpoint being accessed"
    )
    # Which algorithm to use (optional — falls back to rules.yaml default)
    algorithm: Optional[AlgorithmType] = Field(
        default=None,
        description="Rate limiting algorithm to use. Falls back to rule config if not specified."
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "client_id": "user_123",
                "resource": "api/payments",
                "algorithm": "sliding_window"
            }
        }
    )


class RateLimitResponse(BaseModel):
    """
    Shape of the response for POST /api/v1/ratelimit/check
    This is what the calling service receives back.
    """
    # The critical field — true means allow, false means block
    allowed: bool = Field(description="Whether the request should be allowed")

    # Total limit for this client/resource combination
    limit: int = Field(description="Maximum requests allowed in the window")

    # How many requests are left before hitting the limit
    remaining: int = Field(description="Requests remaining in current window")

    # Unix timestamp when the window resets
    reset_at: int = Field(description="Unix timestamp when the rate limit resets")

    # How long to wait before retrying (null if allowed)
    retry_after: Optional[int] = Field(
        default=None,
        description="Seconds to wait before retrying. Null if request was allowed."
    )

    # Which algorithm handled this request
    algorithm: str = Field(description="Algorithm used to evaluate this request")


class HealthResponse(BaseModel):
    """Shape of GET /health response."""
    status: str
    redis: str
    environment: str


class RuleUpdateRequest(BaseModel):
    """Shape of PUT /api/v1/rules/{client_id} request."""
    resource: str = Field(default="*")
    algorithm: AlgorithmType
    limit: int = Field(gt=0)
    window_seconds: Optional[int] = Field(default=60, gt=0)
    refill_rate: Optional[int] = Field(default=None, gt=0)
    burst_capacity: Optional[int] = Field(default=None, gt=0)
