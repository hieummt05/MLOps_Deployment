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
    monkeypatch.setattr(connectors, "reviews", scraper)
    monkeypatch.setattr(
        http,
        "post",
        Mock(
            return_value=Mock(json=lambda: {"sentiment": "positive", "confidence": 0.9})
        ),
    )
    result = client.post(f"/connectors/sync/{connector_id}", headers=auth)
    assert result.json()["synced_count"] == 1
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


def test_analysis_auto_keeps_per_row_routing(client, auth, monkeypatch):
    from services import ingestion

    predict = Mock(
        return_value={
            "sentiment": "neutral",
            "confidence": 0.9,
            "auto_routing": {"final_tier": "vip", "escalations": 2},
        }
    )
    monkeypatch.setattr(ingestion, "auto_route_predict", predict)
    response = client.post(
        "/analyze-csv",
        params={"apply_mode": "auto"},
        files={"file": ("reviews.csv", "text\nfirst\nsecond", "text/csv")},
        headers=auth,
    )
    assert response.json()["tier_distribution"]["vip"] == 2
    assert response.json()["escalations_total"] == 4
    assert predict.call_count == 2
