from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

# Tracks every rate limit decision — label by algorithm and result
rate_limit_requests_total = Counter(
    "rate_limit_requests_total",
    "Total number of rate limit checks",
    ["algorithm", "result"],   # result = "allowed" or "blocked"
)


def record_decision(algorithm: str, allowed: bool) -> None:
    result = "allowed" if allowed else "blocked"
    rate_limit_requests_total.labels(algorithm=algorithm, result=result).inc()


def get_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
