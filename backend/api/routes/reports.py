"""HTTP endpoints for reports."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import reports as service

api_router = APIRouter()


@api_router.get("/export/report/{project_id}")
def generate_professional_report(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.reports."""
    return service.generate_professional_report(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/export/excel/{project_id}")
def export_csv_report(
    project_id: int,
    sentiment: str = None,
    limit: int = 0,
    db: Session = Depends(get_db),
    scope: str = 'history',
    source: str = None,
    emotion: str = None,
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.reports."""
    return service.export_csv_report(
        project_id=project_id,
        sentiment=sentiment,
        limit=limit,
        db=db,
        scope=scope, source=source, emotion=emotion, current_user=current_user,
    )


@api_router.get("/export/global/excel")
def export_global_csv(
    sentiment: str = None,
    limit: int = 0,
    source: str = None,
    emotion: str = None,
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.reports."""
    return service.export_global_csv(
        sentiment=sentiment, limit=limit, source=source, emotion=emotion, current_user=current_user
    )
