"""Regression: an upstream failure must never look like a successful release."""
from unittest.mock import Mock
import pytest
from clients import http


@pytest.fixture(autouse=True)
def demo(monkeypatch):
    monkeypatch.setenv("LIFECYCLE_URL", "http://fake")
    monkeypatch.setenv("LIFECYCLE_TOKEN", "test")


@pytest.mark.parametrize("upstream,expected", [(500,502),(409,409),(200,200)])
def test_promote_requires_gate(client,auth,monkeypatch,upstream,expected):
    call = Mock(return_value=Mock(status_code=upstream, json=lambda:{"status":"queued"}))
    monkeypatch.setattr(http,"post",call)
    response = client.post("/api/deploy-model",params={"version":"2","model_name":"Emotion-50K-basic"},headers=auth)
    assert response.status_code==expected
    assert call.call_args.args[0]=="http://fake/control/release"
    if expected==200:
        assert response.json()["status"]=="queued"


def test_wrong_target_and_legacy_build_blocked(client,auth):
    assert client.post("/api/deploy-model",params={"version":"2","model_name":"VIP"},headers=auth).status_code==400
    assert client.post("/api/build-deploy",params={"version":"2"},headers=auth).status_code==410


def test_only_fixed_batch(client,auth,monkeypatch):
    params = {"tier":"basic","project_id":1,"dataset_source":"mongodb_logs"}
    assert client.post("/api/train",params=params,headers=auth).status_code==400
    params["dataset_source"]="validated_15k_plus_100"
    assert client.post("/api/train",params=params,headers=auth).status_code==400
    params["dataset_source"]="validated_50k_plus_100"
    call = Mock(return_value=Mock(status_code=200,json=lambda:{"dag_run_id":"demo_123"}))
    monkeypatch.setattr(http,"post",call)
    response = client.post("/api/train",params=params,headers=auth)
    assert response.json()=={"status":"queued","message":"demo_123"}
    assert call.call_args.args[0]=="http://fake/control/train"
