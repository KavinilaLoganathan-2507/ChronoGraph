from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import get_logger
from app.graph.connection import Neo4jConnectionError

logger = get_logger(__name__)


def _error_payload(status_code: int, error: str, detail: object) -> dict:
    return {
        "status": "error",
        "status_code": status_code,
        "error": error,
        "detail": detail,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent JSON exception handlers to the FastAPI app."""

    @app.exception_handler(Neo4jConnectionError)
    async def neo4j_connection_error_handler(
        _request: Request, exc: Neo4jConnectionError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content=_error_payload(503, "neo4j_unavailable", str(exc)),
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=_error_payload(400, "invalid_parameter", str(exc)),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.status_code, "http_error", exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload(422, "validation_error", exc.errors()),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=_error_payload(500, "internal_server_error", "An unexpected error occurred."),
        )
