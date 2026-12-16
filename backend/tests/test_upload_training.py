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
    assert send(client, auth, b"", 9999).status_code == 404
    controller.assert_not_called()
