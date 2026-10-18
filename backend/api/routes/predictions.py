"""HTTP endpoints for predictions."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import predictions as service

api_router = APIRouter()


@api_router.post("/predict")
async def predict(
    review_text: str,
    project_id: int,
    model_version: str = "Production",
    rating: int = None,
    app_version: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.predictions."""
    return await service.predict(
        review_text=review_text,
        project_id=project_id,
        model_version=model_version,
        rating=rating,
        app_version=app_version,
        db=db,
        current_user=current_user,
    )
