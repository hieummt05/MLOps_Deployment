"""Lifecycle tests use fake resources and a cooperative worker only."""

import threading
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
from app import create_app
from core import lifecycle
from workers import review_worker


def test_shutdown_stops_worker_before_closing_resources(monkeypatch):
    stopped = threading.Event()
    runtime = Mock()
    runtime.close.side_effect = lambda: stopped.is_set() or pytest.fail(
        "worker still running"
    )
    monkeypatch.setattr(lifecycle, "runtime", runtime)
    monkeypatch.setattr(lifecycle.Base.metadata, "create_all", Mock())
    monkeypatch.setattr(lifecycle.BaseHitl.metadata, "create_all", Mock())
    monkeypatch.setattr("db.bootstrap.migrate_db", Mock())

    def worker(stop):
        stop.wait()
        stopped.set()

    monkeypatch.setattr(review_worker, "redis_worker", worker)
    with TestClient(create_app()):
        runtime.initialize.assert_called_once()
    runtime.close.assert_called_once()


def test_failed_startup_closes_partial_resources(monkeypatch):
    runtime = Mock()
    runtime.initialize.side_effect = RuntimeError("fixture startup failed")
    monkeypatch.setattr(lifecycle, "runtime", runtime)
    with pytest.raises(RuntimeError, match="fixture startup failed"):
        with TestClient(create_app(start_worker=False)):
            pass
    runtime.close.assert_called_once()
