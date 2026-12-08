from unittest.mock import Mock

import pytest
from requests.exceptions import HTTPError

from clients import http
from clients.model import predict_checked


def test_predict_checked_raises_on_429(monkeypatch):
    response = Mock()
    response.status_code = 429
    response.raise_for_status.side_effect = HTTPError("429 Too Many Requests")
    monkeypatch.setattr(http, "post", Mock(return_value=response))

    with pytest.raises(HTTPError):
        predict_checked(
            "http://model-service:8000", "Great app", "default", timeout=3
        )

    response.json.assert_not_called()


def test_predict_checked_returns_model_result_200ok(monkeypatch):
    expected = {"emotion_labels": ["joy"]}
    response = Mock()
    response.json.return_value = expected

    fake_post = Mock(return_value=response)
    monkeypatch.setattr(http, "post", fake_post)

    result = predict_checked(
        "http://model-service:8000", "Great app", "default", timeout=3
    )

    assert result == expected
    fake_post.assert_called_once_with(
        "http://model-service:8000/predict",
        params={"review": "Great app", "project_id": "default"},
        timeout=3,
    )
    response.raise_for_status.assert_called_once()
