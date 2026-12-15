"""Request-scoped database sessions and JWT-only bearer authentication."""

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from core.config import get_jwt_secret, ALGORITHM
from core.security import effective_role
from db.models import User
from db.runtime import SessionLocal, SessionLocalHitl
from repositories.auth import find_user_by_username

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_hitl():
    db = SessionLocalHitl()
    try:
        yield db
    finally:
        db.close()


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[ALGORITHM])
        user = find_user_by_username(db, payload.get("sub"))
        if not user:
            raise HTTPException(status_code=401)
        # Recheck the grant on every request, including tokens issued before rotation.
        role = effective_role(user.role)
        if role != user.role:
            # Never flush a temporary admin role into the users table.
            db.expunge(user)
            user.role = role
        return user
    except JWTError:
        raise HTTPException(status_code=401)
