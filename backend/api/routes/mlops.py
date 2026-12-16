"""HTTP endpoints for mlops."""

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import mlops as service

api_router = APIRouter()


@api_router.get("/models")
def get_models(current_user: User = Depends(get_current_user)):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.get_models(current_user=current_user)


@api_router.get("/models/compare")
def compare_models(
    v1: str,
    v2: str,
    m1_name: str = "Sentiment_Basic_Model",
    m2_name: str = "Sentiment_Basic_Model",
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.compare_models(
        v1=v1, v2=v2, m1_name=m1_name, m2_name=m2_name, current_user=current_user
    )


@api_router.post("/deploy-model")
def deploy_model(
    version: str, model_name: str, current_user: User = Depends(get_current_user)
):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.deploy_model(
        version=version, model_name=model_name, current_user=current_user
    )


@api_router.post("/build-deploy")
def build_deploy(version: str, current_user: User = Depends(get_current_user)):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.build_deploy(version=version, current_user=current_user)


@api_router.get("/datasets")
def get_datasets(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.get_datasets(project_id=project_id, db=db, current_user=current_user)


@api_router.get("/datasets/workspace")
def workspace_batches(project_id: int, current_user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    return service.workspace_batches(project_id, current_user, db)


@api_router.post("/datasets/workspace/preview")
def workspace_preview(project_id: int, dataset_name: str, tier: str,
                      current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.workspace_preview(project_id, dataset_name, tier, current_user, db)


@api_router.post("/datasets/preview")
def preview(file: UploadFile, project_id: int, tier: str,
            current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.preview(file, project_id, tier, current_user, db)


@api_router.post("/train")
def train(
    dataset_source: str,
    project_id: int,
    tier: str = "basic",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.train(
        dataset_source=dataset_source,
        project_id=project_id,
        tier=tier,
        current_user=current_user,
        db=db,
    )


@api_router.get("/airflow/runs")
def airflow_runs(current_user: User = Depends(get_current_user)):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.airflow_runs(current_user=current_user)


@api_router.get("/github/runs")
def github_runs(current_user: User = Depends(get_current_user)):
    """HTTP adapter; workflow lives in services.mlops."""
    return service.github_runs(current_user=current_user)
