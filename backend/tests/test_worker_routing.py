from unittest.mock import Mock

import pytest
from core.config import QUEUE_NAME
from db.models import Ticket
from services import routing
from workers import review_worker


def test_auto_worker_saves_vip_as_final_tier(resources, monkeypatch):
    # Project 2 trong fixture đã được cấu hình Auto.
    message = {"project_id": 2, "text": "Worker smoke review"}

    fake_predict = Mock(side_effect=[
        {"emotion_labels": []},  # Basic: không có nhãn hợp lệ
        {
            "emotion_labels": ["joy"],
            "sentiment": "positive",
            "confidence": 0.8,
            "model_info": {"version": "vip-test"},
        },
    ])
    monkeypatch.setattr(routing, "predict_checked", fake_predict)
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", Mock())

    with resources.session_factory() as db:
        review_worker.process_review(message, db)

    # Worker không trả kết quả cho frontend: đọc History để kiểm tra.
    saved = resources.mongo_database.predictions_log.find_one(
        {"project_id": 2, "text": "Worker smoke review"}
    )
    assert fake_predict.call_count == 2
    assert saved is not None
    assert saved["routed_tier"] == "vip"
    assert saved["model_version"] == "vip-test"
    assert saved["source"] == "webhook_async"


@pytest.mark.parametrize("accept,expected_status", [(True, "ok"), (False, "degraded")])
def test_worker_records_basic_when_accepted_or_vip_fails(resources, monkeypatch, accept, expected_status):
    basic = {"emotion_labels": ["joy"], "sentiment": "positive"}
    transport = Mock(side_effect=[basic, {"emotion_labels": []}])
    monkeypatch.setattr(routing, "should_accept_basic", lambda result: accept)
    monkeypatch.setattr(routing, "predict_checked", transport)
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", Mock())
    with resources.session_factory() as db:
        review_worker.process_review({"project_id": 2, "text": "queued"}, db)
    saved = resources.mongo_database.predictions_log.find_one({"text": "queued"})
    path = ["basic"] if accept else ["basic", "vip"]
    assert saved["routing"] == {"attempted_tiers": path, "final_tier": "basic"}
    assert saved["routed_tier"] == "basic"
    assert saved["status"] == expected_status
    assert saved["emotion_labels"] == ["joy"]
    assert transport.call_count == len(path)


def test_worker_does_not_persist_or_alert_without_prediction(resources, monkeypatch):
    monkeypatch.setattr(routing, "predict_checked", Mock(return_value={"emotion_labels": []}))
    alerts = Mock()
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", alerts)
    with resources.session_factory() as db:
        with pytest.raises(routing.TierUnavailable):
            review_worker.process_review({"project_id": 2, "text": "unavailable"}, db)
        assert db.query(Ticket).count() == 0
    assert resources.mongo_database.predictions_log.count_documents({}) == 0
    alerts.assert_not_called()


def test_collect_to_queue_to_worker_history(client, resources, monkeypatch):
    response = client.post("/api/collect/project-two", json={
        "api_key": "other-key", "text": "queue integration smoke",
    })
    assert response.status_code == 200
    assert resources.redis.llen(QUEUE_NAME) == 1
    transport = Mock(side_effect=[
        {"emotion_labels": []},
        {"emotion_labels": ["anger"], "sentiment": "negative", "model_info": {"version": "vip-test"}},
    ])
    monkeypatch.setattr(routing, "predict_checked", transport)
    alerts = Mock()
    monkeypatch.setattr(review_worker, "check_and_trigger_alerts", alerts)
    stop = Mock()
    stop.is_set.side_effect = [False, True]  # consume exactly one queued message
    review_worker.redis_worker(stop)
    assert resources.redis.llen(QUEUE_NAME) == 0
    saved = resources.mongo_database.predictions_log.find_one({"text": "queue integration smoke"})
    assert saved["routed_tier"] == "vip" and saved["status"] == "ok"
    assert saved["project_id"] == 2 and saved["source"] == "webhook_async"
    with resources.session_factory() as db:
        assert db.query(Ticket).filter_by(project_id=2, review_text=saved["text"]).count() == 1
    alerts.assert_called_once()
