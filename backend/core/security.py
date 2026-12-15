"""Password and token primitives; no database initialization."""

import hashlib

from passlib.context import CryptContext
from core import config
from jose import jwt
from datetime import datetime, timedelta
from core.config import get_jwt_secret, ALGORITHM

pwd_context = CryptContext(schemes=["bcrypt"])


def demo_role():
    """Bind temporary grants to this demo, without storing the invite itself."""
    code = config.DEMO_ADMIN_INVITE
    if len(code) < 32:
        return None
    return "demo:" + hashlib.sha256(code.encode()).hexdigest()


def effective_role(stored_role):
    if stored_role and stored_role.startswith("demo:"):
        return "admin" if stored_role == demo_role() else "user"
    return stored_role


def create_access_token(data: dict):
    return jwt.encode(
        {**data, "exp": datetime.utcnow() + timedelta(days=1)},
        get_jwt_secret(),
        algorithm=ALGORITHM,
    )


def validate_admin_password(password):
    """bcrypt accepts at most 72 UTF-8 bytes; never silently truncate a secret."""
    if len(password.strip()) < 12 or len(password.encode("utf-8")) > 72:
        raise ValueError("Admin password must have 12+ characters and at most 72 UTF-8 bytes")
