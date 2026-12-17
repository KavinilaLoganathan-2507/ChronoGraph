from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.graph.connection import get_neo4j_manager


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Handle application startup and shutdown lifecycle events."""
    settings = get_settings()
    logger = get_logger(__name__)
    neo4j_manager = get_neo4j_manager()
    logger.info(
        "Starting %s v%s in %s mode on port %s",
        settings.app_name,
        settings.app_version,
        settings.environment,
        settings.backend_port,
    )
    neo4j_status, neo4j_detail = neo4j_manager.check_health()
    logger.info("Neo4j startup status: %s (%s)", neo4j_status, neo4j_detail)
    yield
    neo4j_manager.close()
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the ChronoGraph FastAPI application."""
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title=f"{settings.app_name} API",
        description="Temporal GraphRAG for Enterprise Forensics",
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "title": "Temporal GraphRAG for Enterprise Forensics",
            "health": "/api/health",
            "docs": "/api/docs",
        }

    return app


app = create_app()
