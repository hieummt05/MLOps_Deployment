"""Persistence queries for projects."""

from sqlalchemy import or_
from db.models import AlertRule, DataSource, Project, SystemConfig, Ticket


def list_project(db):
    """Execute the get_projects database query; caller owns the transaction."""
    return db.query(Project).all()


def list_project_by_owner(current_user, db):
    """Execute the get_projects database query; caller owns the transaction."""
    return (
        db.query(Project)
        .filter(or_(Project.owner_id == current_user.id, Project.owner_id == None))
        .all()
    )


def find_project_by_name(db, name):
    """Execute the create_project database query; caller owns the transaction."""
    return db.query(Project).filter(Project.name == name).first()


def delete_alert_rule_for_project(db, project_id):
    """Execute the delete_project database query; caller owns the transaction."""
    return db.query(AlertRule).filter(AlertRule.project_id == project_id).delete()


def delete_ticket_for_project(db, project_id):
    """Execute the delete_project database query; caller owns the transaction."""
    return db.query(Ticket).filter(Ticket.project_id == project_id).delete()


def delete_data_source_for_project(db, project_id):
    """Execute the delete_project database query; caller owns the transaction."""
    return db.query(DataSource).filter(DataSource.project_id == project_id).delete()


def find_system_config(db):
    """Execute the get_sys_config database query; caller owns the transaction."""
    return db.query(SystemConfig).first()
