"""Auth workflows; HTTP handling is in api.routes."""

from fastapi import HTTPException
from sqlalchemy.orm import Session
from repositories import auth as repository
from fastapi.security import OAuth2PasswordRequestForm
from core.security import pwd_context, create_access_token


def login(form_data: OAuth2PasswordRequestForm = None, db: Session = None):
    user = repository.find_user_by_username(db, form_data.username)
    if not user or not pwd_context.verify(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400)
    return {
        "access_token": create_access_token({"sub": user.username, "role": user.role}),
        "token_type": "bearer",
        "role": user.role,
    }
