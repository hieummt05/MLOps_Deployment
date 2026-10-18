"""Persistence queries for auth."""

from db.models import User


def find_user_by_username(db, username: str):
    """Execute the login database query; caller owns the transaction."""
    return db.query(User).filter(User.username == username).first()
