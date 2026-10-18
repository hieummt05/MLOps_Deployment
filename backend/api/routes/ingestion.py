"""HTTP endpoints for ingestion."""

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import ingestion as service

api_router = APIRouter()


@api_router.post("/analyze-csv")
async def analyze_csv(
    file: UploadFile = File(...),
    project_id: int = None,
    dataset_name: str = None,
    apply_mode: str = None,
    model_key: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.ingestion."""
    return await service.analyze_csv(
        file=file,
        project_id=project_id,
        dataset_name=dataset_name,
        apply_mode=apply_mode,
        model_key=model_key,
        db=db,
        current_user=current_user,
    )


@api_router.post("/collect/{project_uuid}")
async def collect_comment(project_uuid: str, data: dict, db: Session = Depends(get_db)):
    """HTTP adapter; workflow lives in services.ingestion."""
    return await service.collect_comment(project_uuid=project_uuid, data=data, db=db)
