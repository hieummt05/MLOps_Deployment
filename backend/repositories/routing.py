"""Persistence queries for routing."""

from db.models import Project


def find_project_by_id(db, pid_int):
    """Execute the resolve_project_routing database query; caller owns the transaction."""
    return db.query(Project).filter(Project.id == pid_int).first()
