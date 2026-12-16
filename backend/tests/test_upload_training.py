from unittest.mock import Mock

import pytest

from clients import http
from core.security import create_access_token


@pytest.fixture
def controller(monkeypatch):
    monkeypatch.setenv("LIFECYCLE_URL", "http://trainer")
    monkeypatch.setenv("LIFECYCLE_TOKEN", "test")
    call = Mock(return_value=Mock(status_code=200, json=lambda: {"source": "upload_" + "a"*32}))
    monkeypatch.setattr(http, "post", call)
    return call


def send(client, auth, content, project=1, tier="basic"):
    return client.post("/api/datasets/preview", headers=auth,
                       params={"project_id": project, "tier": tier},
                       files={"file": ("example.csv", content, "text/csv")})


@pytest.mark.parametrize("content", [
    b"", b"text,emotion", b"text,label\nhello,joy", b"text,emotion\n,anger",
    b"text,emotion\na,neutral", b"text,emotion\na,joy,anger", b"text,emotion\n\xff,joy",
    b'text,emotion\n"a,joy', b'text,emotion\na"b,joy',
    b"text,emotion\nHello,joy\n HELLO ,anger", b"text,emotion\na,joy\n" + b"a,joy\n"*250,
])
def test_invalid_no_dispatch(client, auth, controller, content):
    assert send(client, auth, content).status_code == 422
    controller.assert_not_called()


def test_preview_and_dispatch(client, auth, controller):
    batch = send(client, auth, '\ufefftext,emotion\n"ok, yes",joy\nOK， YES,joy', tier="vip")
    assert batch.status_code == 200
    data = controller.call_args.kwargs["json"]
    assert data["total"] == 2 and data["rows"] == [[2, "ok, yes", 0]]
    assert controller.call_args.args[0].endswith("/preview")
    params = dict(dataset_source=batch.json()["source"], project_id=1, tier="vip")
    controller.return_value.json = lambda: {"dag_run_id":"demo_vip_test"}
    assert client.post("/api/train", headers=auth, params=params).json()["message"] == "demo_vip_test"
    assert "rows" not in controller.call_args.kwargs["json"]
    controller.return_value.status_code = 410
    assert client.post("/api/train", headers=auth, params=params).status_code == 410


def test_access(client, auth, controller):
    other = {"Authorization": "Bearer " + create_access_token({"sub":"alice"})}
    assert send(client, other, b"").status_code == 403
    assert send(client, auth, b"", 0).status_code == 422
    assert send(client, auth, b"text,emotion\nok,joy", -1).status_code == 422
    assert send(client, auth, b"", 9999).status_code == 404
    controller.assert_not_called()


def test_csv_and_demo_allow_global(client, auth, controller):
    assert send(client, auth, b"text,emotion\nhello,joy", 0).status_code == 200
    assert controller.call_args.kwargs["json"]["project_id"] == 0
    controller.return_value.json = lambda: {"dag_run_id": "demo_basic_global"}
    for source in ("validated_50k_plus_100", "upload_" + "a"*32):
        result = client.post("/api/train", headers=auth, params=dict(
            dataset_source=source, tier="basic", project_id=0))
        assert result.status_code == 200
        assert controller.call_args.kwargs["json"]["project_id"] == 0


def test_workspace_batch_uses_verified_snapshot(client, auth, controller, resources):
    from db.bootstrap import ensure_training_index

    mongo = resources.mongo_database
    batches = mongo.training_datasets
    batches.create_index([("text", 1), ("dataset_name", 1)], unique=True)
    ensure_training_index(batches)
    ensure_training_index(batches)
    ids = []
    for pid, label in [(1, "joy"), (2, "fear")]:
        key = str(mongo.predictions_log.insert_one(dict(
            project_id=pid, text="Same original", emotion="joy")).inserted_id)
        ids.append(key)
        params = dict(dataset_name="Reviewed", project_id=pid)
        assert client.post("/api/correction/submit-audit", headers=auth,
                           params=params, json=[key]).status_code == 422
        assert client.post("/api/correction", headers=auth, params=dict(
            project_id=pid, prediction_id=key, corrected_sentiment=label)).status_code == 200
        assert client.post("/api/correction/submit-audit", headers=auth,
                           params=params, json=[key]).json()["count"] == 1
    batches.insert_many([
        dict(project_id=1, dataset_name="Raw", text="not reviewed", emotion="anger", source="csv_upload"),
        dict(project_id=1, dataset_name="Old", text="legacy", emotion="joy", source="hitl_audit"),
        dict(project_id=2, dataset_name="Private", text="other", emotion="fear", source="hitl_audit", verified_by=1),
    ])
    route = "/api/datasets/workspace"
    assert client.get(route, headers=auth, params={"project_id":1}).json() == [{"name":"Reviewed","count":1}]
    mongo.predictions_log.insert_one(dict(project_id=1, text="legacy", is_audited=True, emotion_corrected="joy"))
    assert client.get(route, headers=auth, params={"project_id":1}).json() == [{"name":"Reviewed","count":1}]
    assert client.get(route, headers=auth, params={"project_id":0}).status_code == 422
    user = {"Authorization": "Bearer " + create_access_token({"sub":"alice"})}
    assert client.get(route, headers=user, params={"project_id":2}).status_code == 403
    params = dict(project_id=1, tier="vip", dataset_name="Private")
    assert client.post(route+"/preview", headers=auth, params=params).status_code == 404
    controller.assert_not_called()

    def fake(url, json, **kwargs):
        if url.endswith("/preview"):
            return Mock(status_code=200, json=lambda:dict(source="upload_"+str(json["project_id"])*32, accepted=100, file_sha=json["file_sha"]))
        result = [{"dag_run_id":"demo_vip_qa", "state":"success", "conf":{
            "tier":"vip", "upload":{"file_sha":digest}}}] if url.endswith("/runs") else [
            {"name":"Emotion-50K-vip", "version":"2", "upload":{"file_sha":digest}}]
        return Mock(status_code=200, json=lambda:result)

    controller.side_effect = fake
    for pid, label in ((1, 0), (2, 2)):
        batches.insert_many([dict(project_id=pid, dataset_name="Reviewed", source="hitl_audit",
                                  text=f"Reviewed {n}", emotion="anger", verified_by=1) for n in range(99)])
        result = client.post(route+"/preview", headers=auth, params=dict(
            project_id=pid, tier="vip", dataset_name="Reviewed"))
        assert result.status_code == 200 and result.json()["workspace_id"] == pid
        assert controller.call_args.kwargs["json"]["rows"][0] == [2,"Same original",label]
        assert len(controller.call_args.kwargs["json"]["rows"]) == 100
        digest = result.json()["file_sha"]
        assert client.get("/api/airflow/runs", headers=auth).json()[0]["conf"]["upload"]["workspace_id"] == pid
        assert client.get("/api/models", headers=auth).json()[0]["upload"]["batch"] == "Reviewed"


def test_workspace_batch_rejects_bad_or_oversized_data(client, auth, controller, resources):
    col = resources.mongo_database.training_datasets
    common = dict(project_id=1, dataset_name="x", source="hitl_audit", verified_by=1)
    col.insert_many([dict(common, text="TEST", emotion="joy"), dict(common, text="test", emotion="fear")])
    def preview():
        return client.post("/api/datasets/workspace/preview", headers=auth,
                           params=dict(project_id=1, tier="basic", dataset_name="x"))
    assert "conflicting" in preview().json()["detail"]
    col.insert_many([dict(common, text=str(i), emotion="joy") for i in range(249)])
    assert "250" in preview().json()["detail"]
    controller.assert_not_called()


def test_workspace_gate_pre_post_and_dispatch(client, auth, controller, resources):
    col = resources.mongo_database.training_datasets
    common = dict(project_id=1, dataset_name="x", source="hitl_audit", verified_by=1, emotion="joy")
    col.insert_many([dict(common, text=f"review {i}") for i in range(99)])
    col.insert_one(dict(common, text=" REVIEW 0 "))
    def preview():
        return client.post("/api/datasets/workspace/preview", headers=auth,
                           params=dict(project_id=1, tier="basic", dataset_name="x"))
    def trigger(source, tier="basic"):
        return client.post("/api/train", headers=auth,
                           params=dict(project_id=1, tier=tier, dataset_source=source, accepted=999))
    assert "99/100" in preview().json()["detail"]
    controller.assert_not_called()
    col.insert_one(dict(common, text="one more"))
    accepted = 99
    token = "upload_" + "d"*32
    def fake(url, json, **kwargs):
        if url.endswith("/preview"):
            return Mock(status_code=200, json=lambda:dict(source=token, accepted=accepted, file_sha=json["file_sha"]))
        return Mock(status_code=200, json=lambda:dict(dag_run_id="qa"))
    controller.side_effect = fake
    assert "99/100" in preview().json()["detail"]
    assert trigger(token).status_code == 410
    accepted = 100
    assert preview().json()["accepted"] == 100
    assert trigger(token, "vip").status_code == 410
    assert trigger(token).json()["message"] == "qa"
    col.update_one({"text":"one more"}, {"$set":{"emotion":"fear"}})
    assert trigger(token).status_code == 409
    col.delete_one({"text":"one more"})
    assert trigger(token).status_code == 422
    assert sum(c.args[0].endswith("/train") for c in controller.call_args_list) == 1


def test_crawler_update_needs_reconfirmation(client, auth, resources):
    collection = resources.mongo_database.predictions_log
    key = collection.insert_one(dict(project_id=1, text="First", emotion="joy")).inserted_id
    params = dict(project_id=1, prediction_id=str(key), corrected_sentiment="fear")
    assert client.post("/api/correction", headers=auth, params=dict(params, review_sha="obsolete")).status_code == 409
    assert client.post("/api/correction", headers=auth, params=params).status_code == 200
    collection.update_one({"_id":key}, {"$set":{"text":"Changed"}})
    response = client.post("/api/correction/submit-audit", headers=auth, json=[str(key)],
                           params=dict(project_id=1, dataset_name="review"))
    assert response.status_code == 409
    assert resources.mongo_database.training_datasets.count_documents({}) == 0
