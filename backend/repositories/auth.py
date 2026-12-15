"""Persistence queries for auth."""

from db.models import User


def find_user_by_username(db, username: str):
    """Execute the login database query; caller owns the transaction."""
    return db.query(User).filter(User.username == username).first()


def add_user(db, username: str, hashed_password: str, role: str):
    db.add(User(username=username, hashed_password=hashed_password, role=role))
