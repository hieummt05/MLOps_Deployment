import csv
import io
import json
from unittest.mock import Mock
from clients import http
from db.models import HitlComment, AuditLog


def test_webhook_key_and_queue(client, resources):
    assert (
        client.post(
            "/collect/project-one", json={"api_key": "wrong", "text": "hello"}
        ).status_code
        == 401
    )
    response = client.post(
        "/collect/project-one",
        json={
            "api_key": "test-api-key",
            "text": "hello",
            "timestamp": "2026-01-01T00:00:00Z",
        },
    )
    assert response.status_code == 200
    data = json.loads(resources.redis.rpop("sentiment_webhook_queue"))
    assert data["project_id"] == 1 and data["text"] == "hello"


def test_feedback_and_dataset(client, auth, resources):
    ident = resources.mongo_database.predictions_log.insert_one(
        {"text": "a review", "sentiment": "negative", "project_id": 1}
    ).inserted_id
    assert (
        client.post(
            "/correction",
            params={
                "prediction_id": str(ident),
                "corrected_sentiment": "joy",
                "project_id": 1,
            },
            headers=auth,
        ).status_code
        == 200
    )
    with resources.hitl_session_factory() as db:
        assert db.query(HitlComment).one().sentiment_label == "joy"
    response = client.post(
        "/correction/submit-audit",
        params={"dataset_name": "human-reviewed", "project_id": 1},
        json=[str(ident)],
        headers=auth,
    )
    assert response.json()["count"] == 1
    assert (
        resources.mongo_database.training_datasets.find_one()["emotion"] == "joy"
    )
    assert resources.mongo_database.predictions_log.find_one()["is_audited"] is True
    with resources.session_factory() as db:
        assert db.query(AuditLog).one().action == "SUBMIT_HITL_BATCH"


def test_audit_log_endpoint_keeps_admin_permission(client, auth):
    from core.security import create_access_token

    assert client.get("/audit-logs", headers=auth).json() == []
    alice = {"Authorization": "Bearer " + create_access_token({"sub": "alice"})}
    assert client.get("/api/audit-logs", headers=alice).status_code == 403


def test_pipeline_dispatch_is_mocked(client, auth, monkeypatch):
    monkeypatch.setenv("LIFECYCLE_URL", "http://trainer.test")
    monkeypatch.setenv("LIFECYCLE_TOKEN", "test-only")
    transport = Mock(return_value=Mock(status_code=200,json=lambda: {"dag_run_id":"demo_mock"}))
    monkeypatch.setattr(http, "post", transport)
    params = {"dataset_source": "mongodb_logs", "project_id": 1, "tier": "basic"}
    assert client.post("/train", params=params, headers=auth).status_code == 400
    transport.assert_not_called()
    response = client.post(
        "/train",
        params={**params,"dataset_source":"validated_50k_plus_100"},
        headers=auth,
    )
    assert response.status_code == 200
    assert response.json() == {"status":"queued","message":"demo_mock"}
    assert transport.call_args.args[0] == "http://trainer.test/control/train"
    assert transport.call_args.kwargs["json"]["tier"] == "basic"


def test_export_alias_returns_csv(client, auth, resources):
    resources.mongo_database.predictions_log.insert_one(
        {"text": "hello", "sentiment": "positive", "project_id": 1}
    )
    response = client.get("/export/excel/1", headers=auth)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "hello" in response.text


def test_history_and_exports_preserve_sentiment_and_emotion(client, auth, resources):
    log = resources.mongo_database.predictions_log
    for fields in [
        dict(text="legacy", sentiment="neutral"),
        dict(text="corrected", sentiment="positive", emotion="joy",
             emotion_corrected="anger", sentiment_corrected="negative"),
        dict(text="single", sentiment="neutral", emotion_labels=["no_emotion"]),
    ]:
        log.insert_one(dict(project_id=1, source="csv_upload", **fields))

        log.insert_one(dict(project_id=0, source="csv_upload", **fields))
    history = client.get("/api/user-history", params={"project_id": 1}, headers=auth).json()
    by_text = {row["text"]: row for row in history}
    assert by_text["legacy"]["emotion"] is None
    assert by_text["single"]["emotion"] == "no_emotion"
    for path in ("/api/export/excel/1", "/api/export/global/excel"):
        res = client.get(path, headers=auth)
        assert res.status_code == 200
        rows = csv.DictReader(io.StringIO(res.content.decode("utf-8-sig")))
        assert {r["text"]: (r["sentiment"], r["emotion"]) for r in rows} == {
            "legacy": ("neutral", ""),
            "corrected": ("negative", "anger"),
            "single": ("neutral", "no_emotion"),
        }
