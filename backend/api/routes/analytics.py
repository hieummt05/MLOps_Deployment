"""HTTP endpoints for analytics."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import analytics as service

api_router = APIRouter()


@api_router.get("/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """Keep the existing admin-only audit history endpoint."""
    return service.get_audit_logs(db=db, current_user=current_user)


@api_router.get("/stats")
def get_stats(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_stats(project_id=project_id, db=db, current_user=current_user)


@api_router.get("/monthly-analytics")
def get_monthly_analytics(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_monthly_analytics(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/analytics/top-issues")
def get_top_issues(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_top_issues(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/analytics/top-positive-issues")
def get_top_positive_issues(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_top_positive_issues(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/analytics/version-negative-sentiment")
def get_version_negative_sentiment(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_version_negative_sentiment(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/analytics/version-sentiment")
def get_version_sentiment(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_version_sentiment(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/analytics/heatmap")
def get_heatmap(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_heatmap(project_id=project_id, db=db, current_user=current_user)


@api_router.get("/analytics/rating-distribution")
def get_rating_distribution(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_rating_distribution(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/daily-analytics")
def get_daily_analytics(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_daily_analytics(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.get("/history")
@api_router.get("/user-history")
def get_history(
    project_id: int = None,
    db: Session = Depends(get_db),
    page: int = None,
    page_size: int = None,
    emotion: str = None,
    source: str = None,
    sentiment: str = None,
    scope: str = 'history',
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.analytics."""
    return service.get_history(project_id=project_id, db=db, page=page, page_size=page_size, emotion=emotion, source=source, sentiment=sentiment, scope=scope, current_user=current_user)
