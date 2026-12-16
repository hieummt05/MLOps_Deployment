from datetime import datetime
from unittest.mock import Mock
from clients import http
from services import connectors, notifications, mlops
from db.models import AlertRule


def test_pipeline_status_uses_fake_github_and_airflow(client, auth, monkeypatch):
    get = Mock(
        side_effect=[
            Mock(json=lambda: {"workflow_runs": [{"id": 101, "status": "completed"}]}),
            Mock(
                json=lambda: {
                    "dag_runs": [{"dag_run_id": "fixture", "state": "success"}]
                }
            ),
        ]
    )
    monkeypatch.setattr(http, "get", get)
    assert client.get("/github/runs", headers=auth).json()[0]["id"] == 101
    assert (
        client.get("/api/airflow/runs", headers=auth).json()[0]["dag_run_id"]
        == "fixture"
    )
    assert get.call_count == 2


def test_google_play_sync_is_mocked_and_deduplicated(
    client, auth, resources, monkeypatch
):
    from workers import crawl
    monkeypatch.setattr(http, "get", Mock(return_value=Mock(json=lambda: {"tier":"basic","model_version":"v1"})))
    monkeypatch.setattr(connectors.stores, "validate", lambda platform,key:key)
    response = client.post(
        "/connectors",
        params={"project_id": 1, "platform": "Google Play", "app_id": "test.app"},
        headers=auth,
    )
    assert response.status_code == 200
    connector_id = client.get(
        "/connectors", params={"project_id": 1}, headers=auth
    ).json()[0]["id"]
    item = {
        "reviewId": "r1",
        "content": "great app",
        "at": datetime(2026, 1, 1),
        "score": 5,
        "reviewCreatedVersion": "1",
    }
    scraper = Mock(return_value=([item, item], None))
    monkeypatch.setattr(connectors.stores, "reviews", scraper)
    monkeypatch.setattr(
        http,
        "post",
        Mock(
            return_value=Mock(json=lambda: {"emotion_labels":["joy"], "confidence": 0.9})
        ),
    )
    result = client.post(f"/connectors/sync/{connector_id}", headers=auth)
    assert result.status_code == 202
    jid=result.json()["job_id"]
    assert client.post(f"/connectors/sync/{connector_id}",headers=auth).json()["job_id"]==jid
    crawl.execute(jid)
    assert client.get("/api/connectors/jobs/"+jid,headers=auth).json()["saved"]==1
    assert resources.mongo_database.predictions_log.count_documents({}) == 1
    assert scraper.call_count == 2
    # Model service does not use the former backend admin-bypass credential.
    assert "headers" not in http.post.call_args.kwargs


def test_alert_cooldown_and_outbound_transports(resources, monkeypatch):
    from db.models import Project

    with resources.session_factory() as db:
        project = db.query(Project).filter_by(id=1).one()
        project.slack_webhook = "https://example.invalid/slack"
        project.support_email = "test@example.invalid"
        db.add(AlertRule(project_id=1, name="negative", threshold=50, channel="Slack"))
        db.commit()
        resources.mongo_database.predictions_log.insert_many(
            [
                {
                    "project_id": 1,
                    "sentiment": "negative",
                    "timestamp": datetime.utcnow(),
                }
                for _ in range(10)
            ]
        )
        post = Mock()
        email = Mock()
        monkeypatch.setattr(http, "post", post)
        monkeypatch.setattr(notifications, "send_email", email)
        notifications.check_and_trigger_alerts(1, db)
        notifications.check_and_trigger_alerts(1, db)
        assert post.call_count == email.call_count == 1


def test_registry_metrics_preserve_real_zeroes(monkeypatch):
    transport = Mock(
        side_effect=[
            Mock(json=lambda: {"model_version": {"run_id": "r"}}),
            Mock(
                json=lambda: {
                    "run": {
                        "data": {
                            "metrics": [
                                {"key": "accuracy", "value": 0},
                                {"key": "latency", "value": 12.5},
                            ]
                        }
                    }
                }
            ),
        ]
    )
    monkeypatch.setattr(http, "get", transport)
    assert mlops.get_mlflow_metrics_internal("model", "1") == {
        "accuracy": 0,
        "f1": None,
        "precision": None,
        "latency": 12.5,
    }


def test_csv_rejects_instant_auto_apply(client, auth, resources, monkeypatch):
    predict = Mock()
    monkeypatch.setattr(http, "post", predict)
    response = client.post(
        "/analyze-csv", params={"apply_mode": "auto"},
        files={"file": ("reviews.csv", "text\nfirst", "text/csv")}, headers=auth,
    )
    assert response.status_code == 400
    assert "manual or router" in response.json()["detail"]
    predict.assert_not_called()
    assert not resources.mongo_database.predictions_log.find_one()


def test_csv_defaults_to_router_independent_of_dashboard(client, auth, monkeypatch):
    from services import routing
    predict = Mock(side_effect=[
        {"tier": "pro"}, {"sentiment": "positive", "emotion_labels": ["joy"]},
    ])
    monkeypatch.setattr(routing, "predict_checked", predict)
    response = client.post(
        "/api/analyze-csv",
        files={"file": ("reviews.csv", "text\nfirst", "text/csv")}, headers=auth,
    )
    assert response.status_code == 200
    assert response.json()["apply_mode"] == "router"
    assert [c.args[0] for c in predict.call_args_list] == [
        routing.ROUTER_URL, routing.TIER_URLS["pro"],
    ]


def test_csv_router_saves_real_tiers_and_no_escalation(client, auth, resources, monkeypatch):
    from services import routing
    result = {"sentiment": "positive", "emotion_labels": ["joy"], "confidence": 0.01}
    predict = Mock(side_effect=[{"tier": "pro"}, result, {"tier": "basic"}, result])
    monkeypatch.setattr(routing, "predict_checked", predict)
    response = client.post(
        "/api/analyze-csv", params={"apply_mode": "router", "project_id": 1},
        files={"file": ("reviews.csv", "text\nfirst\nsecond", "text/csv")}, headers=auth,
    )
    assert response.status_code == 200
    assert response.json()["tier_distribution"] == {"basic": 1, "pro": 1, "vip": 0}
    assert response.json()["escalations_total"] == 0
    assert all(c.args[2] == "1" for c in predict.call_args_list)
    saved = resources.mongo_database.predictions_log.find_one({"text": "first"})
    assert saved["routed_tier"] == "pro" and saved["apply_mode"] == "router"
    assert saved["emotion_labels"] == ["joy"]


def test_csv_invalid_router_no_partial_history(client, auth, resources, monkeypatch):
    from services import routing
    predict = Mock(side_effect=[{"tier": "pro"}, {"sentiment": "positive", "emotion_labels": ["joy"]}, {"tier": "premium"}])
    monkeypatch.setattr(routing, "predict_checked", predict)
    response = client.post(
        "/analyze-csv", params={"apply_mode": "router"},
        files={"file": ("reviews.csv", "text\nfirst\nsecond", "text/csv")}, headers=auth,
    )
    assert response.status_code == 503 and predict.call_count == 3
    assert not resources.mongo_database.predictions_log.find_one()
