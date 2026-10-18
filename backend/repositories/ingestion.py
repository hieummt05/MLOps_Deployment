"""Persistence queries for ingestion."""

from db.models import Project, SystemConfig


def find_system_config(db):
    """Execute the analyze_csv database query; caller owns the transaction."""
    return db.query(SystemConfig).first()


def find_project(db, project_uuid):
    """Execute the collect_comment database query; caller owns the transaction."""
    return db.query(Project).filter(Project.uuid == project_uuid).first()
