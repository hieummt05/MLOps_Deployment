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


def test_multiple_reviewed_datasets_per_workspace(client, resources, auth):
    from core.security import create_access_token
    from db.bootstrap import ensure_training_index
    mongo = resources.mongo_database
    ensure_training_index(mongo.training_datasets)

    def confirm(pid, text, label="joy"):
        key = str(mongo.predictions_log.insert_one(dict(project_id=pid, text=text)).inserted_id)
        assert client.post("/api/correction", headers=auth, params=dict(
            prediction_id=key, project_id=pid, corrected_sentiment=label)).status_code == 200
        return key

    def save(pid, mode, name, *keys):
        return client.post("/api/correction/submit-audit", headers=auth, json=list(keys),
                           params=dict(dataset_name=name, project_id=pid, mode=mode))

    def listing(pid, headers=auth):
        return client.get("/api/correction/datasets", headers=headers, params={"project_id": pid})

    a = confirm(1, "A review")
    b = confirm(1, "Another review")
    c = confirm(2, "A review")
    assert listing(1).json() == []
    assert save(1, "append", "first", a).status_code == 404
    assert save(1, "create", "first", a).json()["total"] == 1
    assert client.post("/api/correction", headers=auth, params=dict(
        project_id=1, prediction_id=a, corrected_sentiment="joy")).status_code == 200
    assert save(1, "append", "first", a).json()["skipped"] == 1
    assert mongo.predictions_log.find_one({"project_id":1,"text":"A review"})["is_audited"]
    assert save(1, "create", " first ", b).status_code == 409
    assert save(1, "create", "second", a).status_code == 200
    assert save(2, "append", "second", c).status_code == 404
    assert save(2, "create", "first", c).status_code == 200
    assert save(1, "append", "first", b, a).json() == {
        "status":"success", "count":1, "skipped":1, "total":2}
    assert save(1, "append", "first", confirm(1," A  REVIEW ")).json()["skipped"] == 1
    assert save(1, "append", "first", confirm(1,"A REVIEW","fear")).status_code == 409
    assert save(1, "append", "first", c).status_code == 404
    assert listing(1).json() == [{"name":"first","count":2},{"name":"second","count":1}]
    alice = {"Authorization":"Bearer " + create_access_token({"sub":"alice"})}
    assert listing(1, alice).status_code == 403
    assert listing(2, alice).json() == [{"name":"first","count":1}]
    mongo.training_datasets.insert_many([dict(project_id=1, dataset_name="first", text=str(i),
        emotion="joy", source="hitl_audit", verified_by=1) for i in range(248)])
    assert save(1, "append", "first", confirm(1,"extra")).status_code == 422
    assert listing(1).json()[0]["count"] == 250
