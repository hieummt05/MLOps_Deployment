"""HTTP endpoints for connectors."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import connectors as service

api_router = APIRouter()


@api_router.get("/connectors")
def get_connectors(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.get_connectors(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.post("/connectors")
def create_connector(
    project_id: int,
    platform: str,
    app_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.create_connector(
        project_id=project_id,
        platform=platform,
        app_id=app_id,
        db=db,
        current_user=current_user,
    )


@api_router.delete("/connectors/{connector_id}")
def delete_connector(
    connector_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.delete_connector(
        connector_id=connector_id, db=db, current_user=current_user
    )


@api_router.post("/connectors/sync/{connector_id}")
def sync_connector(
    connector_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.sync_connector(
        connector_id=connector_id, db=db, current_user=current_user
    )


@api_router.get("/connectors/harvest")
def harvest_data(
    platform: str,
    app_id: str,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.harvest_data(
        platform=platform, app_id=app_id, limit=limit, current_user=current_user
    )


@api_router.get("/compare-tiers")
def compare_tiers(review_text: str, current_user: User = Depends(get_current_user)):
    """HTTP adapter; workflow lives in services.connectors."""
    return service.compare_tiers(review_text=review_text, current_user=current_user)
