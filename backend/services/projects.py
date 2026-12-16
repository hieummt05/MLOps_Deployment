"""Projects workflows; HTTP handling is in api.routes."""

from repositories import predictions as prediction_repository

from workers.crawl import rotate
from sqlalchemy.exc import IntegrityError
import secrets
import uuid
from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import DataSource, Project, User
from core.config import TIER_URLS
from services.routing import active_tier
from services.access import verify_project_access, log_audit
from repositories import projects as repository
from repositories.system_config import find_system_config


def get_projects(db: Session = None, current_user: User = None):
    from sqlalchemy import or_

    if current_user.role in ["admin", "ai_engineer", "analyst"]:
        projects = repository.list_project(db)
    else:
        # Show projects owned by user OR projects with no owner (legacy)
        projects = repository.list_project_by_owner(current_user, db)
    return [
        {
            "id": p.id,
            "uuid": p.uuid,
            "name": p.name,
            "description": p.description,
            "api_key": p.api_key,
            "monitor_strategy": p.monitor_strategy,
            "apply_mode": getattr(p, "apply_mode", "manual") or "manual",
            "model_key": active_tier(p.model_key),
        }
        for p in projects
    ]


def get_project_details(project_id: int, db: Session = None, current_user: User = None):
    p = verify_project_access(project_id, current_user, db)
    return {
        "id": p.id,
        "uuid": p.uuid,
        "name": p.name,
        "api_key": p.api_key,
        "slack_webhook": p.slack_webhook,
        "support_email": p.support_email,
        "monitor_strategy": p.monitor_strategy,
        "apply_mode": getattr(p, "apply_mode", "manual") or "manual",
        "model_key": active_tier(p.model_key),
    }


def create_project(
    name: str,
    description: str = "",
    monitor_type: str = None,
    db: Session = None,
    current_user: User = None,
):
    if repository.find_project_by_name(db, name):
        raise HTTPException(status_code=400, detail="Project name already exists")
    p = Project(
        name=name,
        description=description,
        owner_id=current_user.id,
        uuid=str(uuid.uuid4())[:8],
        api_key=secrets.token_hex(16),
        monitor_strategy=monitor_type,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    if monitor_type == "webhook":
        db.add(
            DataSource(
                project_id=p.id, platform="Webhook", app_id=p.uuid, status="active"
            )
        )
    db.commit()
    return {
        "id": p.id,
        "uuid": p.uuid,
        "name": p.name,
        "description": p.description,
        "api_key": p.api_key,
        "monitor_strategy": p.monitor_strategy,
    }


def delete_project(project_id: int, db: Session = None, current_user: User = None):
    p = verify_project_access(project_id, current_user, db)
    if current_user.role != "admin" and p.owner_id != current_user.id:
        raise HTTPException(status_code=403)
    repository.delete_alert_rule_for_project(db, project_id)
    repository.delete_ticket_for_project(db, project_id)
    repository.delete_data_source_for_project(db, project_id)
    db.delete(p)
    db.commit()
    prediction_repository.delete_many(
        {"project_id": {"$in": [project_id, str(project_id)]}}
    )
    return {"status": "success"}


def update_project_config(
    project_id: int,
    slack_webhook: str = None,
    support_email: str = None,
    monitor_strategy: str = None,
    db: Session = None,
    current_user: User = None,
):
    p = verify_project_access(project_id, current_user, db)

    # If strategy is changing, clear existing project data as requested
    if monitor_strategy is not None and monitor_strategy != p.monitor_strategy:
        if monitor_strategy not in ("crawler","webhook"):
            raise HTTPException(422,"Unknown monitoring strategy")
        rotate(db,p)

    if slack_webhook is not None:
        p.slack_webhook = slack_webhook
    if support_email is not None:
        p.support_email = support_email
    if monitor_strategy is not None:
        p.monitor_strategy = monitor_strategy
    db.commit()
    return p


def reset_project_strategy(
    project_id: int, db: Session = None, current_user: User = None
):
    p = verify_project_access(project_id, current_user, db)
    rotate(db,p)
    p.monitor_strategy = None
    db.commit()
    return {"status": "success"}


def update_project_model_config(
    project_id: int,
    apply_mode: str = None,
    model_key: str = None,
    db: Session = None,
    current_user: User = None,
):
    """Per-workspace model routing: pick a fixed tier (manual) or enable the
    difficulty router + confidence cascade (auto) for this project's traffic.
    Picking a tier implies manual mode; switching apply_mode keeps the last tier."""
    p = verify_project_access(project_id, current_user, db)
    if apply_mode is not None:
        if apply_mode not in ("manual", "auto"):
            raise HTTPException(status_code=400, detail="Invalid apply_mode")
        p.apply_mode = apply_mode
    if model_key is not None:
        if model_key not in TIER_URLS:
            raise HTTPException(status_code=400, detail="Invalid model_key")
        p.model_key = model_key
        p.apply_mode = "manual"  # picking a tier implies manual mode
    db.commit()
    log_audit(
        db,
        current_user,
        "UPDATE_PROJECT_MODEL",
        f"project {project_id}: mode={p.apply_mode}, tier={p.model_key}",
        project_id=project_id,
    )
    return {"id": p.id, "apply_mode": p.apply_mode, "model_key": p.model_key}


def get_sys_config(db: Session = None, current_user: User = None):
    if current_user.role != "admin":
        raise HTTPException(status_code=403)
    cfg = find_system_config(db)
    if cfg and cfg.current_model_key not in TIER_URLS:
        return {**vars(cfg), "current_model_key": "basic", "model_url": TIER_URLS["basic"]}
    return cfg


def update_sys_config(
    model_key: str = None,
    apply_mode: str = None,
    db: Session = None,
    current_user: User = None,
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403)
    cfg = find_system_config(db)

    # Auto Apply toggle (Basic → VIP)
    if apply_mode is not None:
        if apply_mode not in ("manual", "auto"):
            raise HTTPException(status_code=400, detail="Invalid apply_mode")
        cfg.apply_mode = apply_mode
        log_audit(
            db, current_user, "UPDATE_APPLY_MODE", f"Set apply mode to {apply_mode}"
        )

    # Manual tier selection (also forces manual mode)
    if model_key is not None:
        if model_key not in TIER_URLS:
            raise HTTPException(status_code=400, detail="Invalid model key")
        cfg.current_model_key = model_key
        cfg.model_url = TIER_URLS[model_key]
        cfg.apply_mode = "manual"
        log_audit(
            db,
            current_user,
            "UPDATE_GLOBAL_MODEL",
            f"Changed system model to {model_key}",
        )

    db.commit()
    return cfg

def rename_project(project_id, name, db, user):
    p=verify_project_access(project_id,user,db)
    if user.role!="admin" and p.owner_id!=user.id:
        raise HTTPException(403)
    name=name.strip()
    if not name or len(name)>100 or not name.isprintable():
        raise HTTPException(422,"Name must be 1–100 printable characters")
    p.name=name
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"Project name already exists")
    return {"id":p.id,"name":p.name}
