"""Persistence queries for notifications."""

from db.models import AlertRule, Ticket, Project


def find_project_by_id(db, project_id):
    return db.query(Project).filter(Project.id == project_id).first()


def list_alert_rule_for_project(db, project_id):
    """Execute the get_alerts database query; caller owns the transaction."""
    return db.query(AlertRule).filter(AlertRule.project_id == project_id).all()


def find_alert_rule_by_id(alert_id, db):
    """Execute the delete_alert database query; caller owns the transaction."""
    return db.query(AlertRule).filter(AlertRule.id == alert_id).first()


def list_ticket_for_project(db, project_id):
    """Execute the get_tickets database query; caller owns the transaction."""
    return db.query(Ticket).filter(Ticket.project_id == project_id).all()
