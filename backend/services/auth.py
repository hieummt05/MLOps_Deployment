"""Auth workflows; HTTP handling is in api.routes."""

from secrets import compare_digest

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from repositories import auth as repository
from fastapi.security import OAuth2PasswordRequestForm
from core import config
from core.security import (
    create_access_token, demo_role, effective_role, pwd_context, validate_admin_password,
)


def register(db: Session, username: str, password: str, invite: str):
    username = username.strip()
    if not username or len(username) > 64 or not username.isprintable():
        raise HTTPException(400, "Enter a valid username (1–64 characters).")
    role = "user"
    if config.DEMO_ADMIN_INVITE:
        role = demo_role()
        if role is None:
            raise HTTPException(503, "Demo registration is not configured correctly.")
        if not compare_digest(invite.strip().encode(), config.DEMO_ADMIN_INVITE.encode()):
            raise HTTPException(403, "Enter a valid demo invite code.")
    elif invite.strip():
        raise HTTPException(403, "Demo registration is not enabled.")

    try:
        validate_admin_password(password)
    except ValueError:
        raise HTTPException(400, "Use at least 12 characters and at most 72 UTF-8 bytes.") from None

    if username == config.BOOTSTRAP_ADMIN_USERNAME.strip() or repository.find_user_by_username(db, username):
        raise HTTPException(409, "Username already taken.")
    repository.add_user(db, username, pwd_context.hash(password), role)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # Another request may have claimed the unique username after the lookup.
        if repository.find_user_by_username(db, username):
            raise HTTPException(409, "Username already taken.") from None
        raise
    return {"username": username, "role": effective_role(role)}


def login(form_data: OAuth2PasswordRequestForm = None, db: Session = None):
    user = repository.find_user_by_username(db, form_data.username)
    if (not user or len(form_data.password.encode()) > 72
            or not pwd_context.verify(form_data.password, user.hashed_password)):
        raise HTTPException(status_code=400, detail="Invalid username or password.")
    role = effective_role(user.role)
    return {
        "access_token": create_access_token({"sub": user.username, "role": role}),
        "token_type": "bearer",
        "role": role,
    }
