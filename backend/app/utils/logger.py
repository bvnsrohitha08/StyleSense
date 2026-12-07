"""Application logging setup with basic secret redaction."""

from __future__ import annotations

import logging
import re

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(
            r"((?:password|jwt_secret_key|ai_service_secret|x-ai-service-secret|api_key|secret|token)\s*[=:]\s*)([^\s,;]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
)


class SensitiveDataFilter(logging.Filter):
    """Redact common secret patterns if accidentally included in log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = message
        for pattern, replacement in _SENSITIVE_PATTERNS:
            redacted = pattern.sub(replacement, redacted)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure consistent application-wide logging."""
    resolved_level = getattr(logging, (level or "INFO").strip().upper(), logging.INFO)
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=resolved_level,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        )
    else:
        root_logger.setLevel(resolved_level)

    sensitive_filter = SensitiveDataFilter()
    for handler in root_logger.handlers:
        if not any(isinstance(f, SensitiveDataFilter) for f in handler.filters):
            handler.addFilter(sensitive_filter)


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the specified module."""
    return logging.getLogger(name)
