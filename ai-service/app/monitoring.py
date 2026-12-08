
"""Prometheus monitoring for StyleSense FastAPI services."""

from time import perf_counter

from fastapi import Depends, FastAPI, Request, Response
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
from app.security.service_auth import require_ai_service_secret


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

    model_requests = Counter(
        "llm_requests",
        "Groq inference attempts by operation, configured model, and outcome",
        ["operation", "model", "outcome"],
        registry=registry,
    )
    model_duration = Histogram(
        "llm_request_duration_seconds",
        "Time spent waiting for a Groq inference response",
        ["operation", "model"],
        registry=registry,
    )
    model_tokens = Counter(
        "llm_tokens",
        "Provider-reported prompt and completion tokens",
        ["operation", "model", "token_type"],
        registry=registry,
    )
    policy_overrides = Counter(
        "ai_policy_overrides",
        "Assistant replies returned by deterministic policy instead of an LLM",
        ["operation"],
        registry=registry,
    )

    def record_provider_metrics(
        operation: str,
        model: str,
        values: dict[str, int | float | None],
    ) -> None:
        if values.get("policy_override"):
            policy_overrides.labels(operation=operation).inc()
            return

        success = values.get("success")
        if success is not None:
            model_requests.labels(
                operation=operation,
                model=model,
                outcome="success" if success else "error",
            ).inc()

        elapsed = values.get("elapsed_seconds")
        if isinstance(elapsed, (int, float)) and elapsed >= 0:
            model_duration.labels(operation=operation, model=model).observe(elapsed)

        for token_type in ("prompt", "completion"):
            token_count = values.get(f"{token_type}_tokens")
            if isinstance(token_count, (int, float)) and token_count >= 0:
                model_tokens.labels(
                    operation=operation,
                    model=model,
                    token_type=token_type,
                ).inc(token_count)

    app.state.record_provider_metrics = record_provider_metrics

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

    @app.get(
        "/metrics",
        include_in_schema=False,
        dependencies=[Depends(require_ai_service_secret)],
    )
    def metrics():
        return Response(
            content=generate_latest(registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )
