"""Shared workspace access rules and audit recording."""

from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import User, AuditLog
from repositories import access as repository


def log_audit(
    db: Session, user: User, action: str, details: str, project_id: int = None
):
    db.add(
        AuditLog(
            user_id=user.id,
            username=user.username,
            action=action,
            details=details,
            project_id=project_id,
        )
    )
    db.commit()


def verify_project_access(project_id: int, user: User, db: Session):
    if project_id == 0:
        if user.role in ["admin", "analyst", "ai_engineer"]:
            return None
        raise HTTPException(status_code=403, detail="Global access restricted")
    project = repository.find_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role in ["admin", "analyst", "ai_engineer"] or project.owner_id == user.id:
        return project
    raise HTTPException(status_code=403, detail="Access denied")
