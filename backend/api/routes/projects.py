"""HTTP endpoints for projects."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.models import User
from api.dependencies import get_current_user, get_db
from services import projects as service

api_router = APIRouter()


@api_router.get("/projects")
def get_projects(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.get_projects(db=db, current_user=current_user)


@api_router.get("/projects/{project_id}")
def get_project_details(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.get_project_details(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.post("/projects")
def create_project(
    name: str,
    description: str = "",
    monitor_type: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.create_project(
        name=name,
        description=description,
        monitor_type=monitor_type,
        db=db,
        current_user=current_user,
    )


@api_router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.delete_project(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.put("/projects/{project_id}/config")
def update_project_config(
    project_id: int,
    slack_webhook: str = None,
    support_email: str = None,
    monitor_strategy: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.update_project_config(
        project_id=project_id,
        slack_webhook=slack_webhook,
        support_email=support_email,
        monitor_strategy=monitor_strategy,
        db=db,
        current_user=current_user,
    )


@api_router.post("/projects/{project_id}/reset-strategy")
def reset_project_strategy(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.reset_project_strategy(
        project_id=project_id, db=db, current_user=current_user
    )


@api_router.post("/projects/{project_id}/model-config")
def update_project_model_config(
    project_id: int,
    apply_mode: str = None,
    model_key: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.update_project_model_config(
        project_id=project_id,
        apply_mode=apply_mode,
        model_key=model_key,
        db=db,
        current_user=current_user,
    )


@api_router.get("/system/config")
def get_sys_config(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.get_sys_config(db=db, current_user=current_user)


@api_router.post("/system/config")
def update_sys_config(
    model_key: str = None,
    apply_mode: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """HTTP adapter; workflow lives in services.projects."""
    return service.update_sys_config(
        model_key=model_key, apply_mode=apply_mode, db=db, current_user=current_user
    )

@api_router.patch("/projects/{project_id}")
def rename_project(project_id: int, name: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return service.rename_project(project_id,name,db,current_user)
