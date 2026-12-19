from fastapi import APIRouter

from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.documents import router as documents_router
from app.api.routes.entities import router as entities_router
from app.api.routes.graph import router as graph_router
from app.api.routes.health import router as health_router
from app.api.routes.investigations import router as investigations_router
from app.api.routes.temporal import router as temporal_router
from app.api.routes.timeline import router as timeline_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(dashboard_router)
api_router.include_router(documents_router)
api_router.include_router(entities_router)
api_router.include_router(graph_router)
api_router.include_router(investigations_router)
api_router.include_router(temporal_router)
api_router.include_router(timeline_router)
