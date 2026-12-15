"""Isolated databases and transports; tests never contact running services."""

import pytest
import mongomock
import fakeredis
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app import create_app
from db.models import Base, BaseHitl, User, Project, SystemConfig
from db.runtime import runtime
from core.security import pwd_context, create_access_token


@pytest.fixture(autouse=True)
def synthetic_security_configuration(monkeypatch):
    # Unit tests never depend on a developer's real environment or credentials.
    monkeypatch.setattr("core.config.SECRET_KEY", "synthetic-unit-test-jwt-secret-not-for-deployment")
    monkeypatch.setattr("core.config.BOOTSTRAP_ADMIN_USERNAME", "admin")
    monkeypatch.setattr("core.config.BOOTSTRAP_ADMIN_PASSWORD", "")
    monkeypatch.setattr("core.config.DEMO_ADMIN_INVITE", "")
    monkeypatch.setattr("clients.pipelines.AIRFLOW_AUTH", "test-user:test-password")


@pytest.fixture(autouse=True)
def no_external_http(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("External HTTP is forbidden in tests")

    monkeypatch.setattr("requests.sessions.Session.request", forbidden)


@pytest.fixture
def resources():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    BaseHitl.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    runtime.engine = engine
    runtime.engine_hitl = engine
    runtime.session_factory = factory
    runtime.hitl_session_factory = factory
    runtime.mongo_client = mongomock.MongoClient()
    runtime.mongo_database = runtime.mongo_client["sentiment_db"]
    runtime.redis = fakeredis.FakeRedis(protocol=2)
    with factory() as db:
        db.add_all(
            [
                User(
                    id=1,
                    username="admin",
                    role="admin",
                    hashed_password=pwd_context.hash("test-password"),
                ),
                User(
                    id=2,
                    username="alice",
                    role="user",
                    hashed_password=pwd_context.hash("test-password"),
                ),
                Project(
                    id=1,
                    uuid="project-one",
                    name="One",
                    api_key="test-api-key",
                    owner_id=1,
                    apply_mode="manual",
                    model_key="basic",
                ),
                Project(
                    id=2,
                    uuid="project-two",
                    name="Two",
                    api_key="other-key",
                    owner_id=2,
                    apply_mode="auto",
                    model_key="standard",
                ),
                SystemConfig(
                    id=1,
                    current_model_key="basic",
                    model_url="http://model-service:8000",
                    apply_mode="manual",
                ),
            ]
        )
        db.commit()
    yield runtime
    runtime.close()


@pytest.fixture
def client(resources):
    with TestClient(
        create_app(initialize_resources=False, start_worker=False)
    ) as client:
        yield client


@pytest.fixture
def auth():
    return {
        "Authorization": "Bearer "
        + create_access_token({"sub": "admin", "role": "admin"})
    }
