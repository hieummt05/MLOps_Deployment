"""Persistence queries for connectors."""

from db.models import DataSource


def list_data_source_for_project(db, project_id):
    """Execute the get_connectors database query; caller owns the transaction."""
    return db.query(DataSource).filter(DataSource.project_id == project_id).all()


def delete_data_source_for_project(db, project_id):
    """Execute the create_connector database query; caller owns the transaction."""
    return db.query(DataSource).filter(DataSource.project_id == project_id).delete()


def find_data_source_by_id(connector_id, db):
    """Execute the delete_connector database query; caller owns the transaction."""
    return db.query(DataSource).filter(DataSource.id == connector_id).first()
