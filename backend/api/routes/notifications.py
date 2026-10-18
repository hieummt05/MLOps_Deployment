"""HTTP endpoints for notifications."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import notifications as service

api_router = APIRouter()


@api_router.get("/alerts")
def get_alerts(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.get_alerts(project_id=project_id, db=db, current_user=current_user)


@api_router.post("/alerts")
def create_alert(
    project_id: int,
    name: str,
    threshold: int,
    channel: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.create_alert(
        project_id=project_id,
        name=name,
        threshold=threshold,
        channel=channel,
        db=db,
        current_user=current_user,
    )


@api_router.delete("/alerts/{alert_id}")
def delete_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.delete_alert(alert_id=alert_id, db=db, current_user=current_user)


@api_router.post("/alerts/test/{alert_id}")
def test_alert_rule(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.test_alert_rule(alert_id=alert_id, db=db, current_user=current_user)


@api_router.get("/tickets")
def get_tickets(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.get_tickets(project_id=project_id, db=db, current_user=current_user)


@api_router.post("/tickets/forward")
def forward_tickets_to_support(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.notifications."""
    return service.forward_tickets_to_support(
        project_id=project_id, db=db, current_user=current_user
    )
