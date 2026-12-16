"""HTTP endpoints for feedback."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db, get_db_hitl
from services import feedback as service

api_router = APIRouter()


@api_router.post("/correction")
def correction(
    prediction_id: str,
    corrected_sentiment: str,
    project_id: int,
    source_epoch: str = None,
    review_sha: str = None,
    db: Session = Depends(get_db),
    db_hitl: Session = Depends(get_db_hitl),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.feedback."""
    return service.correction(
        prediction_id=prediction_id,
        corrected_sentiment=corrected_sentiment,
        project_id=project_id,
        source_epoch=source_epoch,
        review_sha=review_sha,
        db=db,
        db_hitl=db_hitl,
        current_user=current_user,
    )


@api_router.get("/hitl-audit")
def get_hitl_audit(
    project_id: int = None,
    db: Session = Depends(get_db_hitl),
    access_db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.feedback."""
    return service.get_hitl_audit(
        project_id=project_id, db=db, access_db=access_db, current_user=current_user
    )


@api_router.post("/hitl-audit")
def add_hitl_audit(
    project_id: int,
    text: str,
    sentiment: str,
    notes: str = "",
    timestamp: str = None,
    db: Session = Depends(get_db_hitl),
    access_db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.feedback."""
    return service.add_hitl_audit(
        project_id=project_id,
        text=text,
        sentiment=sentiment,
        notes=notes,
        timestamp=timestamp,
        db=db,
        access_db=access_db, current_user=current_user,
    )


@api_router.get("/correction/datasets")
def audit_datasets(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.audit_datasets(project_id, current_user, db)


@api_router.post("/correction/submit-audit")
def submit_audit_batch(
    dataset_name: str,
    project_id: int,
    prediction_ids: list[str],
    mode: str = None,
    source_epoch: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.feedback."""
    return service.submit_audit_batch(
        dataset_name=dataset_name,
        project_id=project_id,
        source_epoch=source_epoch,
        prediction_ids=prediction_ids,
        mode=mode,
        db=db,
        current_user=current_user,
    )
