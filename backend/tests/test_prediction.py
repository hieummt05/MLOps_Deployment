import io
from unittest.mock import Mock, call
import pytest
from clients import http
from services.routing import (
    resolve_project_routing,
    auto_route_predict,
    predict_review_two_tier,
)
from services import predictions, routing
from requests.exceptions import HTTPError


@pytest.mark.parametrize("score,accepted", [(0.949, False), (0.95, True), (1, True),
                                            (True, False), (None, False), (1.1, False)])
def test_basic_50k_early_exit(score, accepted):
    basic = dict(tier="basic", model_version="single-50k-v1", confidence=score,
                 confidence_source="uncalibrated_single_label")
    assert routing.should_accept_basic(basic) is accepted
    assert routing.should_accept_basic({**basic, "model_version":"single-50k-v2"}) is accepted
    assert not routing.should_accept_basic({**basic, "model_version":"single-50k-v2-debug"})
    assert not routing.should_accept_basic({**basic, "model_version":"single-15k-v1"})


@pytest.mark.parametrize("score,path", [(0.95, ["basic"]), (0.949, ["basic","vip"])])
def test_50k_real_policy_reports_first_score(score,path):
    def model(tier):
        return dict(tier=tier, model_version="single-50k-v1",
                    confidence=score if tier=="basic" else 0.99,
                    confidence_source="uncalibrated_single_label")
    result = routing.predict_two_tier(model,routing.should_accept_basic)
    assert result["routing"] == dict(attempted_tiers=path,final_tier=path[-1],
                                     basic_score=score,threshold=0.95)


def model_result(sentiment="positive", confidence=0.95):
    return {
        "emotion_labels": ["joy"],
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
    assert response.json()["emotion"] == "joy"
    assert "sentiment" not in response.json()
    saved = resources.mongo_database.predictions_log.find_one()
    assert saved["text"] == "great app" and saved["routed_tier"] == "basic"
    assert saved["source"] == "instant_analysis"
    assert transport.call_args.kwargs["params"]["project_id"] == "1"


def test_failed_manual_service_does_not_fabricate_neutral(
    client, auth, resources, monkeypatch
):
    monkeypatch.setattr(http, "post", Mock(side_effect=HTTPError("offline")))
    response = client.post(
        "/predict", params={"review_text": "hello", "project_id": 1}, headers=auth
    )
    assert response.status_code == 503
    assert resources.mongo_database.predictions_log.find_one() is None


@pytest.mark.parametrize("tier", ["basic", "pro", "vip"])
def test_bulk_router_calls_one_tier_even_on_low_confidence(monkeypatch, tier):
    predict = Mock(side_effect=[
        {"tier": tier, "router_version": "demo"},
        {"emotion_labels": ["joy"], "confidence": 0, "tier": tier},
    ])
    monkeypatch.setattr(routing, "predict_checked", predict)
    result = auto_route_predict("sample", "22")
    assert result["routing"] == {"attempted_tiers": [tier], "final_tier": tier,
                                  "router_version": "demo"}
    assert predict.call_args_list == [
        call(routing.ROUTER_URL, "sample", "22", timeout=3),
        call(routing.TIER_URLS[tier], "sample", "22", timeout=3),
    ]


@pytest.mark.parametrize("bad", ["standard", "premium", None, [], "router"])
def test_invalid_router_choice_never_reaches_a_tier(monkeypatch, bad):
    predict = Mock(return_value={"tier": bad})
    monkeypatch.setattr(routing, "predict_checked", predict)
    with pytest.raises(routing.TierUnavailable):
        auto_route_predict("sample", "default")
    assert predict.call_count == 1


@pytest.mark.parametrize(
    "dataset_name,collection",
    [(None, "predictions_log"), ("reviewed", "training_datasets")],
)
def test_csv_150_limit_and_destination(
    client, auth, resources, monkeypatch, dataset_name, collection
):
    monkeypatch.setattr(
        http, "post", Mock(return_value=Mock(json=lambda: {**model_result(), "emotion_labels": ["joy"]}))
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
    assert len(response.json()["summary"]) == 8
    assert response.json()["summary"]["joy"] == 150
    assert all(r["emotion"] == "joy" and "sentiment" not in r for r in response.json()["results"])
    assert resources.mongo_database[collection].count_documents({}) == 150
    assert resources.mongo_database[collection].find_one()["text"] == "review 0"

def test_two_tier_falls_back_to_basic():
    def fake_model(tier):
        if tier == "vip":
            raise routing.TierUnavailable("VIP timed out")
        return {"emotion_labels": ["anger"]}

    result = routing.predict_two_tier(fake_model, lambda _: False)

    assert result["emotion_labels"] == ["anger"]
    assert result["status"] == "degraded"
    assert result["routing"]["attempted_tiers"] == ["basic", "vip"]
    assert result["routing"]["final_tier"] == "basic"

def test_call_emotion_tier_converts_http_error(monkeypatch):
    fake_predict = Mock(side_effect=HTTPError("429 Too Many Requests"))
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    with pytest.raises(routing.TierUnavailable, match="basic"):
        routing.call_emotion_tier("basic", "Great app", "default")

def test_predict_review_two_tier_stops_at_basic(monkeypatch):
    basic_result = {"emotion_labels": ["joy"]}
    fake_call = Mock(return_value=basic_result)
    monkeypatch.setattr(routing, "call_emotion_tier", fake_call)

    def accept_basic(result):
        return True

    result = routing.predict_review_two_tier(
        "Great app",
        "project-demo",
        accept_basic=accept_basic,
    )

    fake_call.assert_called_once_with("basic", "Great app", "project-demo", timeout=3)
    assert result["emotion_labels"] == ["joy"]
    assert result["routing"]["final_tier"] == "basic"

def test_predict_review_two_tier_uses_vip_when_basic_not_accepted(monkeypatch):
    fake_call = Mock(side_effect=[
        {"emotion_labels": ["no_emotion"]},  # Lần gọi thứ nhất
        {"emotion_labels": ["anger"]},       # Lần gọi thứ hai
    ])
    monkeypatch.setattr(routing, "call_emotion_tier", fake_call)

    result = routing.predict_review_two_tier(
        "App is so bad",
        "project-demo",
        accept_basic=lambda _: False,
    )

    assert fake_call.call_args_list == [
        call("basic", "App is so bad", "project-demo", timeout=3),
        call("vip", "App is so bad", "project-demo", timeout=3),
    ]
    assert result["routing"]["final_tier"] == "vip"
    assert result["emotion_labels"] == ["anger"]

def test_call_emotion_tier_rejects_missing_emotion_labels(monkeypatch):
    fake_predict = Mock(return_value={"detail": "Model is busy"})
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    with pytest.raises(routing.TierUnavailable):
        routing.call_emotion_tier("basic", "Great app", "project-demo")


def test_vip_only_gets_remaining_budget_and_late_result_is_discarded(monkeypatch):
    clock = [0.]
    monkeypatch.setattr(routing, "monotonic", lambda: clock[0])
    def serve(tier, review, pid, *, timeout):
        assert timeout == (3 if tier == "basic" else 2.5)
        clock[0] += 2.5 if tier == "basic" else 2.6
        return {"emotion_labels": ["anger"]}
    monkeypatch.setattr(routing, "call_emotion_tier", serve)
    res = routing.predict_review_two_tier("slow", "demo")
    assert res["status"] == "degraded" and res["routing"]["final_tier"] == "basic"


def test_deadline_does_not_call_vip_after_late_basic(monkeypatch):
    clock = [0.]
    monkeypatch.setattr(routing, "monotonic", lambda: clock[0])
    def serve(tier, *args, **kwargs):
        assert tier == "basic"
        clock[0] = 5.1
        return {"emotion_labels": ["anger"]}
    monkeypatch.setattr(routing, "call_emotion_tier", serve)
    with pytest.raises(routing.TierUnavailable, match="deadline"):
        routing.predict_review_two_tier("slow", "demo")

@pytest.mark.parametrize("labels", [None, [], "anger"])
def test_call_emotion_tier_rejects_invalid_labels(labels, monkeypatch):
    fake_predict = Mock(return_value={"emotion_labels": labels})
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    with pytest.raises(routing.TierUnavailable):
        routing.call_emotion_tier("basic", "Great app", "project-demo")

def test_two_tier_uses_vip_when_basic_labels_are_empty(monkeypatch):
    fake_predict = Mock(side_effect=[
        {"emotion_labels": []},           # Basic: kết quả không hợp lệ
        {"emotion_labels": ["anger"]},    # VIP: kết quả hợp lệ
    ])
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    result = routing.predict_review_two_tier(
        "App is so bad",
        "project-demo",
        accept_basic=lambda _: True,
    )

    assert result["routing"]["attempted_tiers"] == ["basic", "vip"]
    assert result["routing"]["final_tier"] == "vip"
    assert result["emotion_labels"] == ["anger"]

def test_two_tier_raises_when_both_tiers_unavailable(monkeypatch):
    fake_predict = Mock(side_effect=[
        {"emotion_labels": []},               # Basic trả dữ liệu không hợp lệ
        HTTPError("429 Too Many Requests"),    # VIP đang bận
    ])
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    with pytest.raises(routing.TierUnavailable):
        routing.predict_review_two_tier(
            "App is so bad",
            "project-demo",
            accept_basic=lambda _: True,
        )

    assert fake_predict.call_count == 2

def test_auto_prediction_returns_503_without_saving_prediction(
    client, auth, resources, monkeypatch
):
    monkeypatch.setattr(
        predictions,
        "resolve_project_routing",
        lambda project_id, db: ("auto", None, "basic"),
    )

    fake_controller = Mock(
        side_effect=routing.TierUnavailable("No valid prediction")
    )
    monkeypatch.setattr(
        predictions, "predict_review_two_tier", fake_controller
    )

    monkeypatch.setattr(
        http, "post", lambda *args, **kwargs: pytest.fail("Unexpected model HTTP call")
    )

    history = resources.mongo_database.predictions_log
    count_before = history.count_documents({})

    response = client.post(
        "/api/predict",
        params={"review_text": "App is so bad", "project_id": 1},
        headers=auth,
    )

    fake_controller.assert_called_once()
    assert response.status_code == 503
    assert history.count_documents({}) == count_before

def test_auto_prediction_returns_vip_and_saves_history(
    client, auth, resources, monkeypatch
):
    monkeypatch.setattr(
        predictions, "resolve_project_routing",
        lambda project_id, db: ("auto", None, "basic"),
    )

    fake_predict = Mock(side_effect=[
        {"emotion_labels": []},  # Basic: không có dự đoán hợp lệ
        {
            "emotion_labels": ["anger"],
            "sentiment": "negative",
            "model_info": {"version": "7"},
        },  # VIP: kết quả hợp lệ
    ])
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    response = client.post(
        "/api/predict",
        params={"review_text": "App is so bad", "project_id": 1},
        headers=auth,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["emotion_labels"] == ["anger"]
    assert body["routing"]["attempted_tiers"] == ["basic", "vip"]
    assert body["routing"]["final_tier"] == "vip"

    saved = resources.mongo_database.predictions_log.find_one(
        {"text": "App is so bad", "project_id": 1}
    )
    assert saved is not None
    assert saved["routed_tier"] == "vip"
    assert saved["routing"] == body["routing"]
    assert saved["emotion_labels"] == ["anger"] and saved["status"] == "ok"
    assert saved["source"] == "instant_analysis"

def test_auto_prediction_stops_at_basic_when_policy_accepts(
    client, auth, resources, monkeypatch
):
    monkeypatch.setattr(
        predictions, "resolve_project_routing",
        lambda project_id, db: ("auto", None, "basic"),
    )

    basic_result = {
        "emotion_labels": ["joy"],
        "emotion": "joy",
        "model_info": {"version": "7"},
    }
    fake_policy = Mock(return_value=True)
    fake_predict = Mock(return_value=basic_result)
    monkeypatch.setattr(routing, "should_accept_basic", fake_policy)
    monkeypatch.setattr(routing, "predict_checked", fake_predict)

    response = client.post(
        "/api/predict",
        params={"review_text": "Great app", "project_id": 1},
        headers=auth,
    )

    assert response.status_code == 200
    body = response.json()
    fake_policy.assert_called_once_with(basic_result)
    fake_predict.assert_called_once()
    assert body["emotion_labels"] == ["joy"]
    assert body["routing"]["attempted_tiers"] == ["basic"]
    assert body["routing"]["final_tier"] == "basic"

    saved = resources.mongo_database.predictions_log.find_one(
        {"text": "Great app", "project_id": 1}
    )
    assert saved is not None
    assert saved["routed_tier"] == "basic"


@pytest.mark.parametrize("payload", [
    {"emotion_labels": ["joy", "anger"]},
    {"emotion_labels": ["negative"]},
    {"emotion_labels": ["joy"], "emotion": "fear"},
    {"emotion_labels": ["joy"], "task": "multilabel_emotion"},
])
def test_rejects_old_or_inconsistent_models(monkeypatch, payload):
    monkeypatch.setattr(routing, "predict_checked", Mock(return_value=payload))
    with pytest.raises(routing.TierUnavailable):
        routing.call_emotion_tier("basic", "test", "default")


@pytest.mark.parametrize("status,attempts", [(429, 5), (500, 1)])
def test_batch_retries_only_rejected_requests(monkeypatch, status, attempts):
    response = Mock(status_code=status, headers={})
    busy = HTTPError(response=response)
    transport = Mock(side_effect=busy)
    monkeypatch.setattr(routing, "sleep", lambda _: None)
    monkeypatch.setattr(routing, "predict_checked", transport)
    with pytest.raises(routing.TierUnavailable):
        routing.batch_tier(routing.call_emotion_tier, "basic", "test", "42")
    assert transport.call_count == attempts


def test_batch_busy_keeps_one_router_choice(monkeypatch):
    busy = HTTPError(response=Mock(status_code=429, headers={}))
    transport = Mock(side_effect=[{"tier": "basic"}, busy,
                                 {"tier": "basic", "emotion_labels": ["joy"]}])
    monkeypatch.setattr(routing, "predict_checked", transport)
    monkeypatch.setattr(routing, "sleep", lambda _: None)
    result = routing.auto_route_predict("sample", "42")
    assert result["routing"]["attempted_tiers"] == ["basic"]
    assert [c.args[0] for c in transport.call_args_list] == [
        routing.ROUTER_URL, routing.TIER_URLS["basic"], routing.TIER_URLS["basic"]]
    assert 0 < transport.call_args.kwargs["timeout"] <= 3


def test_batch_respects_long_retry_after(monkeypatch):
    busy = HTTPError(response=Mock(status_code=429, headers={"Retry-After": "30"}))
    transport = Mock(side_effect=busy)
    monkeypatch.setattr(routing, "predict_checked", transport)
    with pytest.raises(routing.TierUnavailable):
        routing.batch_tier(routing.call_emotion_tier, "basic", "test", "42")
    transport.assert_called_once()
