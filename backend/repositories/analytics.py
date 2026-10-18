"""Persistence queries for analytics."""

from db.models import AuditLog


def recent_audit_logs(db):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100).all()


from db.models import Project


def list_project_ids_by_owner(current_user, db):
    """Execute the get_stats database query; caller owns the transaction."""
    return db.query(Project.id).filter(Project.owner_id == current_user.id).all()
