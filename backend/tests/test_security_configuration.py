"""Security regressions use synthetic credentials and isolated databases only."""

from unittest.mock import Mock

import pytest

from core import config
from core.security import create_access_token, pwd_context
from db.models import User


@pytest.mark.parametrize("prefix", ["", "/api"])
def test_legacy_internal_token_is_not_an_admin_login(client, prefix):
    response = client.get(
        prefix + "/projects",
        headers={"Authorization": "Bearer SYSTEM_INTERNAL_SECRET"},
    )
    assert response.status_code == 401


@pytest.mark.parametrize("value", ["", "short"])
def test_tokens_cannot_be_signed_without_a_strong_configured_secret(monkeypatch, value):
    monkeypatch.setattr(config, "SECRET_KEY", value)
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_access_token({"sub": "admin"})


def test_runtime_configuration_reports_names_not_secret_values(monkeypatch):
    monkeypatch.setattr(config, "DATABASE_URL", "")
    monkeypatch.setattr(config, "MYSQL_URL", "")
    monkeypatch.setattr(config, "SECRET_KEY", "")
    with pytest.raises(RuntimeError) as error:
        config.validate_runtime_config()
    for name in ["DATABASE_URL", "MYSQL_URL", "JWT_SECRET"]:
        assert name in str(error.value)


def test_missing_configuration_fails_before_opening_database(monkeypatch):
    from db import runtime as runtime_module

    monkeypatch.setattr(config, "DATABASE_URL", "")
    factory = Mock()
    monkeypatch.setattr(runtime_module, "create_engine", factory)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        runtime_module.Runtime().initialize()
    factory.assert_not_called()


def test_existing_admin_password_is_not_overwritten(resources, monkeypatch):
    from db.bootstrap import ensure_admin

    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_USERNAME", "admin")
    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_PASSWORD", "unused-new-password")
    with resources.session_factory() as db:
        user = ensure_admin(db)
        assert pwd_context.verify("test-password", user.hashed_password)


def test_fresh_database_requires_explicit_admin_password(resources, monkeypatch):
    from db.bootstrap import ensure_admin

    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_USERNAME", "new-admin")
    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_PASSWORD", "")
    with resources.session_factory() as db:
        with pytest.raises(RuntimeError, match="BOOTSTRAP_ADMIN_PASSWORD"):
            ensure_admin(db)
        assert db.query(User).filter_by(username="new-admin").first() is None


def test_bootstrap_creates_admin_with_supplied_password(resources, monkeypatch):
    from db.bootstrap import ensure_admin

    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_USERNAME", "new-admin")
    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_PASSWORD", "synthetic-strong-password")
    with resources.session_factory() as db:
        user = ensure_admin(db)
        assert user.role == "admin"
        assert pwd_context.verify("synthetic-strong-password", user.hashed_password)


def test_bootstrap_does_not_promote_an_existing_regular_user(resources, monkeypatch):
    from db.bootstrap import ensure_admin

    monkeypatch.setattr(config, "BOOTSTRAP_ADMIN_USERNAME", "alice")
    with resources.session_factory() as db:
        with pytest.raises(RuntimeError, match="not an admin"):
            ensure_admin(db)
        assert db.query(User).filter_by(username="alice").one().role == "user"


def test_admin_password_can_be_rotated_explicitly(resources):
    from manage_admin import reset_admin_password

    with resources.session_factory() as db:
        reset_admin_password(db, "admin", "replacement-test-password")
        user = db.query(User).filter_by(username="admin").one()
        assert pwd_context.verify("replacement-test-password", user.hashed_password)
        assert not pwd_context.verify("test-password", user.hashed_password)


def test_password_rotation_does_not_promote_regular_users(resources):
    from manage_admin import reset_admin_password

    with resources.session_factory() as db:
        with pytest.raises(ValueError, match="existing admin"):
            reset_admin_password(db, "alice", "replacement-test-password")
        assert db.query(User).filter_by(username="alice").one().role == "user"


@pytest.mark.parametrize("value", ["", "short", " " * 20, "x" * 73, "é" * 37])
def test_admin_password_validation_rejects_unsafe_lengths(value):
    from core.security import validate_admin_password

    with pytest.raises(ValueError):
        validate_admin_password(value)


def test_rejected_webhook_key_is_not_written_to_logs(client, capsys):
    supplied_key = "synthetic-sensitive-webhook-key"
    response = client.post(
        "/collect/project-one", json={"api_key": supplied_key, "text": "hello"}
    )
    assert response.status_code == 401
    output = capsys.readouterr()
    assert supplied_key not in output.out + output.err


def test_airflow_without_credentials_does_not_send_a_request(monkeypatch):
    from clients import pipelines

    monkeypatch.setattr(pipelines, "AIRFLOW_AUTH", "")
    transport = Mock()
    monkeypatch.setattr(pipelines.http, "get", transport)
    with pytest.raises(RuntimeError, match="AIRFLOW_AUTH"):
        pipelines.airflow_runs()
    transport.assert_not_called()
