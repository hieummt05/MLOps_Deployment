import pytest

from core import config
from core.security import pwd_context
from db.models import User


INVITE = "synthetic-demo-invite-for-unit-tests"
ACCOUNT = {"username": "demo-reviewer", "password": "tést & #+?= password"}


def login(client, prefix="/api"):
    response = client.post(prefix + "/login", data=ACCOUNT)
    assert response.status_code == 200
    result = response.json()
    return result["role"], {"Authorization": "Bearer " + result["access_token"]}


@pytest.mark.parametrize("prefix", ["", "/api"])
def test_register_then_login(client, resources, prefix):
    response = client.post(prefix + "/register?role=admin", data={**ACCOUNT, "role": "admin"})
    assert response.status_code == 201
    assert response.json() == {"username": ACCOUNT["username"], "role": "user"}
    role, headers = login(client, prefix)
    assert role == "user"
    assert client.get("/api/system/config", headers=headers).status_code == 403
    with resources.session_factory() as db:
        user = db.query(User).filter_by(username=ACCOUNT["username"]).one()
        assert user.hashed_password != ACCOUNT["password"]
        assert pwd_context.verify(ACCOUNT["password"], user.hashed_password)


@pytest.mark.parametrize("replacement", ["", "another-synthetic-demo-invite-for-tests"])
def test_invited_admin_revoked_even_for_existing_token(client, auth, monkeypatch, replacement):
    monkeypatch.setattr(config, "DEMO_ADMIN_INVITE", INVITE)
    for code in ("", "not-the-invite"):
        assert client.post("/register", data={**ACCOUNT, "invite": code}).status_code == 403
    response = client.post("/register", data={**ACCOUNT, "invite": INVITE})
    assert response.status_code == 201 and response.json()["role"] == "admin"
    role, headers = login(client)
    assert role == "admin"
    assert client.get("/api/system/config", headers=headers).status_code == 200
    monkeypatch.setattr(config, "DEMO_ADMIN_INVITE", replacement)
    assert client.get("/api/system/config", headers=headers).status_code == 403
    assert login(client)[0] == "user"
    assert client.get("/api/system/config", headers=auth).status_code == 200


def test_registration_rejections(client, monkeypatch):
    assert client.post("/api/register", params=ACCOUNT).status_code == 422
    for change in ({"username": "   "}, {"password": "short"}, {"password": "é" * 37}):
        assert client.post("/register", data={**ACCOUNT, **change}).status_code == 400
    for name in (" alice ", "admin"):
        assert client.post("/register", data={**ACCOUNT, "username": name}).status_code == 409
    assert client.post("/register", data={**ACCOUNT, "invite": INVITE}).status_code == 403
    monkeypatch.setattr(config, "DEMO_ADMIN_INVITE", "short")
    assert client.post("/register", data={**ACCOUNT, "invite": "short"}).status_code == 503
