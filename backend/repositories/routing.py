"""Persistence queries for routing."""

from db.models import Project, SystemConfig


def find_system_config(db):
    """Execute the get_current_model_url database query; caller owns the transaction."""
    return db.query(SystemConfig).first()


def find_project_by_id(db, pid_int):
    """Execute the resolve_project_routing database query; caller owns the transaction."""
    return db.query(Project).filter(Project.id == pid_int).first()
