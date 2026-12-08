
"""Prometheus monitoring for StyleSense FastAPI services."""

from time import perf_counter

from fastapi import FastAPI, Request, Response
from prometheus_client import (
    CollectorRegistry,
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
    ProcessCollector,
    PlatformCollector,
)


def setup_monitoring(app: FastAPI) -> None:
    registry = CollectorRegistry()

    ProcessCollector(registry=registry)
    PlatformCollector(registry=registry)

    request_count = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "handler", "status"],
        registry=registry,
    )

    request_duration = Histogram(
        "http_request_duration_seconds",
        "HTTP request duration in seconds",
        ["method", "handler"],
        registry=registry,
    )

    requests_in_progress = Gauge(
        "http_requests_in_progress",
        "HTTP requests currently being processed",
        registry=registry,
    )

    @app.middleware("http")
    async def monitor_requests(request: Request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)

        start = perf_counter()
        status = "500"
        requests_in_progress.inc()

        try:
            response = await call_next(request)
            status = str(response.status_code)
            return response

        finally:
            duration = perf_counter() - start
            route = request.scope.get("route")
            handler = getattr(route, "path", "unmatched")

            request_count.labels(
                method=request.method,
                handler=handler,
                status=status,
            ).inc()

            request_duration.labels(
                method=request.method,
                handler=handler,
            ).observe(duration)

            requests_in_progress.dec()

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(
            content=generate_latest(registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )
