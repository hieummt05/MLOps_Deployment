"""HTTP endpoints for auth."""

from fastapi import APIRouter, Depends, Form
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from api.dependencies import get_db
from services import auth as service

api_router = APIRouter()


@api_router.post("/register", status_code=201)
def register(
    username: str = Form(...),
    password: str = Form(...),
    invite: str = Form(""),
    db: Session = Depends(get_db),
):
    return service.register(db, username, password, invite)


@api_router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """HTTP adapter; workflow lives in services.auth."""
    return service.login(form_data=form_data, db=db)
