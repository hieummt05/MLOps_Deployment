"""Public routes are registered both directly and under /api."""

from fastapi import APIRouter
from api.routes import auth
from api.routes import projects
from api.routes import analytics
from api.routes import reports
from api.routes import predictions
from api.routes import feedback
from api.routes import mlops
from api.routes import ingestion
from api.routes import connectors
from api.routes import notifications

api_router = APIRouter()
api_router.include_router(auth.api_router)
api_router.include_router(projects.api_router)
api_router.include_router(analytics.api_router)
api_router.include_router(reports.api_router)
api_router.include_router(predictions.api_router)
api_router.include_router(feedback.api_router)
api_router.include_router(mlops.api_router)
api_router.include_router(ingestion.api_router)
api_router.include_router(connectors.api_router)
api_router.include_router(notifications.api_router)
