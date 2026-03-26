import logging
import json
import uvicorn
from fastapi import FastAPI
from contextlib import asynccontextmanager
from src.api.routes import router, health_router
from src.core.config import settings
from src.core.redis_client import get_redis_pool, close_redis_pool


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        })


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    handlers=[handler],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manages startup and shutdown events.
    Code before `yield` runs when the app starts.
    Code after `yield` runs when the app shuts down.

    This is where we initialize shared resources like
    the Redis connection pool.
    """
    # --- STARTUP ---
    logger.info("Starting Rate Limiter service...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Redis: {settings.redis_host}:{settings.redis_port}")

    # Initialize the Redis connection pool at startup
    # This way the first request does not pay the connection cost
    get_redis_pool()
    logger.info("Redis connection pool initialized")

    yield  # App is running, handle requests

    # --- SHUTDOWN ---
    logger.info("Shutting down Rate Limiter service...")
    await close_redis_pool()
    logger.info("Redis connections closed")


# Create the FastAPI application
app = FastAPI(
    title="Distributed Rate Limiter",
    description=(
        "A standalone rate limiting microservice supporting "
        "Fixed Window, Sliding Window, and Token Bucket algorithms. "
        "Can be used as a sidecar for both internal and external traffic."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI at /docs
    redoc_url="/redoc",     # ReDoc UI at /redoc
)

# Register route groups
app.include_router(health_router)                       # /health
app.include_router(router, prefix="/api/v1")            # /api/v1/...


@app.get("/")
async def root():
    """Root endpoint — confirms the service is running."""
    return {
        "service": "Distributed Rate Limiter",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower()
    )
