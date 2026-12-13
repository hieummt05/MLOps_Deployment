"""Regression cases for the explicitly approved timestamp/metrics fixes."""

from datetime import datetime
import json
import threading
from unittest.mock import Mock
import pytest
from clients import http
from services import mlops
from workers import review_worker


def test_worker_preserves_client_timestamp(resources, monkeypatch):
    stop = threading.Event()
    payload = {"project_id": 1, "text": "bad app", "timestamp": "2026-01-02T03:04:05Z"}
    queue = Mock()

    def pop(*args, **kwargs):
        stop.set()
        return ("queue", json.dumps(payload))

    queue.brpop.side_effect = pop
    monkeypatch.setattr(review_worker, "redis_client", lambda: queue)
    monkeypatch.setattr(
        http,
        "post",
        Mock(
            return_value=Mock(json=lambda: {"emotion_labels": ["anger"], "confidence": 0.9})
        ),
    )
    alerts = Mock()
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", alerts)
    review_worker.redis_worker(stop)
    saved = resources.mongo_database.predictions_log.find_one()
    assert saved["timestamp"] == datetime(2026, 1, 2, 3, 4, 5)
    assert alerts.call_count == 1
    from db.models import Ticket

    with resources.session_factory() as db:
        assert db.query(Ticket).count() == 1


def test_missing_registry_metrics_are_null(monkeypatch):
    monkeypatch.setattr(http, "get", Mock(return_value=Mock(json=lambda: {})))
    assert mlops.get_mlflow_metrics_internal("model", "1") == dict.fromkeys(
        ["accuracy", "f1", "precision", "latency"]
    )


def test_stats_does_not_claim_unmeasured_metrics(client, auth):
    data = client.get("/stats", headers=auth).json()
    assert data["accuracy"] is None and data["drift_score"] is None


@pytest.mark.parametrize("value", [None, "", "invalid"])
def test_invalid_timestamp_uses_current_utc(value):
    from core.timestamps import review_timestamp

    before = datetime.utcnow()
    assert before <= review_timestamp(value) <= datetime.utcnow()


def test_timestamp_converts_offset():
    from core.timestamps import review_timestamp

    assert review_timestamp("2026-01-02T10:04:05+07:00") == datetime(
        2026, 1, 2, 3, 4, 5
    )


def test_worker_continues_after_missing_timestamp(resources, monkeypatch):
    stop = threading.Event()
    payloads = iter(
        [
            {"project_id": 1, "text": "first"},
            {"project_id": 1, "text": "second", "timestamp": "not-a-date"},
        ]
    )

    def pop(*args, **kwargs):
        try:
            return ("queue", json.dumps(next(payloads)))
        except StopIteration:
            stop.set()
            return None

    queue = Mock()
    queue.brpop.side_effect = pop
    monkeypatch.setattr(review_worker, "redis_client", lambda: queue)
    monkeypatch.setattr(
        http, "post", Mock(return_value=Mock(json=lambda: {"emotion_labels": ["joy"]}))
    )
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", Mock())
    before = datetime.utcnow()
    review_worker.redis_worker(stop)
    records = list(resources.mongo_database.predictions_log.find())
    assert [record["text"] for record in records] == ["first", "second"]
    # MongoDB stores datetimes at millisecond precision, not microseconds.
    before = before.replace(microsecond=(before.microsecond // 1000) * 1000)
    assert all(before <= record["timestamp"] <= datetime.utcnow() for record in records)


@pytest.mark.parametrize(
    "value", [float("nan"), float("inf"), -float("inf"), "unknown"]
)
def test_invalid_registry_measurements_are_null(monkeypatch, value):
    monkeypatch.setattr(
        mlops.registry_client,
        "model_version",
        lambda *args: {"model_version": {"run_id": "fixture"}},
    )
    monkeypatch.setattr(
        mlops.registry_client,
        "run",
        lambda *args: {
            "run": {"data": {"metrics": [{"key": "accuracy", "value": value}]}}
        },
    )
    assert mlops.get_mlflow_metrics_internal("fixture", "1")["accuracy"] is None
