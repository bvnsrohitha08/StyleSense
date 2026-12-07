
"""Centralized FastAPI exception handlers mapping database errors to HTTP status codes."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.db.exceptions import (
    DatabaseConflictError,
    DatabaseError,
    DuplicateRecordError,
    InvalidDataError,
    OwnershipViolationError,
    RecordNotFoundError,
)
from app.utils.api_error import APIError

logger = logging.getLogger(__name__)


def _error_response(
    status_code: int,
    detail: str,
    error_code: str
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "detail": detail,
            "error_code": error_code
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain, validation, and fallback exception handlers."""

    @app.exception_handler(APIError)
    async def handle_api_error(
        request: Request,
        exc: APIError
    ) -> JSONResponse:
        logger.warning(
            "API error: %s | Path: %s",
            exc.error_code,
            request.url.path
        )

        return _error_response(
            exc.status_code,
            exc.detail,
            exc.error_code
        )

    @app.exception_handler(RecordNotFoundError)
    async def _handle_not_found(
        _request: Request,
        exc: RecordNotFoundError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            str(exc) or "Requested resource was not found.",
            "not_found",
        )

    @app.exception_handler(OwnershipViolationError)
    async def _handle_ownership_violation(
        _request: Request,
        _exc: OwnershipViolationError,
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_404_NOT_FOUND,
            "Requested resource was not found.",
            "not_found",
        )

    @app.exception_handler(DuplicateRecordError)
    async def _handle_duplicate(
        _request: Request,
        exc: DuplicateRecordError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT,
            str(exc) or "A conflicting record already exists.",
            "duplicate_record",
        )

    @app.exception_handler(DatabaseConflictError)
    async def _handle_conflict(
        _request: Request,
        exc: DatabaseConflictError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT,
            str(exc) or "Operation conflicts with existing records.",
            "database_conflict",
        )

    @app.exception_handler(InvalidDataError)
    async def _handle_invalid_data(
        _request: Request,
        exc: InvalidDataError
    ) -> JSONResponse:
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            str(exc) or "Invalid input data.",
            "invalid_data",
        )

    @app.exception_handler(DatabaseError)
    async def _handle_database_error(
        _request: Request,
        exc: DatabaseError
    ) -> JSONResponse:
        logger.error(
            "Database access layer error: %s",
            type(exc).__name__
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "A database error occurred while processing the request.",
            "database_error",
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_request_validation(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        errors = [
            {
                "loc": list(err.get("loc", ())),
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail": "Request validation failed.",
                "error_code": "validation_error",
                "errors": errors,
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def _handle_sqlalchemy_error(
        _request: Request,
        exc: SQLAlchemyError,
    ) -> JSONResponse:
        logger.error(
            "Unhandled SQLAlchemy error: %s",
            type(exc).__name__
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "A database error occurred while processing the request.",
            "database_error",
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(
        _request: Request,
        exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "Unhandled server exception: %s",
            type(exc).__name__
        )
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "An unexpected internal error occurred.",
            "internal_error",
        )
