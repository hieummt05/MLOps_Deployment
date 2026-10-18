import io
from unittest.mock import Mock
import pytest
from clients import http
from services import routing


def model_result(sentiment="positive", confidence=0.95):
    return {
        "sentiment": sentiment,
        "confidence": confidence,
        "model_info": {"version": "7"},
    }


def test_manual_prediction_saves_history(client, auth, resources, monkeypatch):
    transport = Mock(return_value=Mock(json=lambda: model_result()))
    monkeypatch.setattr(http, "post", transport)
    response = client.post(
        "/api/predict",
        params={"review_text": "great app", "project_id": 1},
        headers=auth,
    )
    assert response.status_code == 200
    assert response.json()["sentiment"] == "positive"
    saved = resources.mongo_database.predictions_log.find_one()
    assert saved["text"] == "great app" and saved["routed_tier"] == "basic"
    assert saved["source"] == "instant_analysis"
    assert transport.call_args.kwargs["params"]["project_id"] == "1"


def test_failed_manual_service_keeps_existing_fallback(
    client, auth, resources, monkeypatch
):
    monkeypatch.setattr(http, "post", Mock(side_effect=RuntimeError("offline")))
    response = client.post(
        "/predict", params={"review_text": "hello", "project_id": 1}, headers=auth
    )
    assert response.json() == {"sentiment": "neutral"}
    saved = resources.mongo_database.predictions_log.find_one()
    assert saved["confidence"] == 0 and saved["model_version"] == "Error"


@pytest.mark.parametrize(
    "conf,expected", [(0.95, ["basic"]), (0.5, ["basic", "standard", "vip"])]
)
def test_cascade(conf, expected, monkeypatch):
    monkeypatch.setattr(routing, "route_difficulty", lambda review: "basic")
    transport = Mock(
        side_effect=lambda tier, *args: model_result(
            confidence=conf if tier != "vip" else 0.99
        )
    )
    monkeypatch.setattr(routing, "call_tier", transport)
    result = routing.auto_route_predict("sample", "default")
    assert [p["tier"] for p in result["auto_routing"]["path"]] == expected


def test_router_failure_uses_heuristic(monkeypatch):
    monkeypatch.setattr(http, "post", Mock(side_effect=RuntimeError("offline")))
    assert routing.route_difficulty("nice app") == "basic"
    assert routing.route_difficulty("nice but not useful") == "pro"


@pytest.mark.parametrize(
    "dataset_name,collection",
    [(None, "predictions_log"), ("reviewed", "training_datasets")],
)
def test_csv_150_limit_and_destination(
    client, auth, resources, monkeypatch, dataset_name, collection
):
    monkeypatch.setattr(
        http, "post", Mock(return_value=Mock(json=lambda: model_result()))
    )
    content = "comment,rating\n" + "\n".join(f"review {i},5" for i in range(160))
    params = {"apply_mode": "manual"}
    if dataset_name:
        params["dataset_name"] = dataset_name
    response = client.post(
        "/analyze-csv",
        params=params,
        files={"file": ("sample.csv", content, "text/csv")},
        headers=auth,
    )
    assert response.status_code == 200
    assert response.json()["total"] == 160 and response.json()["processed"] == 150
    assert resources.mongo_database[collection].count_documents({}) == 150
    assert resources.mongo_database[collection].find_one()["text"] == "review 0"
