"""Persistence queries for feedback."""

from db.models import HitlComment


def find_hitl_comment_for_project(db_hitl, project_id, txt):
    """Execute the correction database query; caller owns the transaction."""
    return (
        db_hitl.query(HitlComment)
        .filter(HitlComment.project_id == project_id, HitlComment.text == txt)
        .first()
    )


def query_hitl_comment(db):
    """Execute the get_hitl_audit database query; caller owns the transaction."""
    return db.query(HitlComment)
