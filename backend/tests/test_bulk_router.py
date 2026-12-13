import json

import pytest
from fastapi.testclient import TestClient

from services import bulk_router


def test_router_prediction_contract(tmp_path, monkeypatch):
    weights = tmp_path / "weights.json"
    monkeypatch.setenv("ROUTER_WEIGHTS", str(weights))
    model = {"version": "test", "idf": [1] * bulk_router.DIM,
             "classes": {tier: {"weights": [0] * bulk_router.DIM, "bias": 0}
                         for tier in bulk_router.TIERS}}
    for tier in bulk_router.TIERS:
        index = next(iter(bulk_router.counts(tier)))
        model["classes"][tier]["weights"][index] = 2
    weights.write_text(json.dumps(model))
    with TestClient(bulk_router.app) as api:
        assert api.get("/readyz").json()["version"] == "test"
        for tier in bulk_router.TIERS:
            assert api.post("/predict", params={"review": tier}).json() == {
                "tier": tier, "router_version": "test"
            }
    del model["classes"]["vip"]
    weights.write_text(json.dumps(model))
    with pytest.raises(ValueError), TestClient(bulk_router.app):
        pass


@pytest.mark.parametrize("params", [
    {"model_key": "premium"}, {"model_key": "standard"}, {"apply_mode": "router"},
])
def test_unsupported_global_settings(client, auth, params):
    assert client.post("/api/system/config", params=params, headers=auth).status_code == 400
