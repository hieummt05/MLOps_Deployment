from __future__ import annotations

import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Any, Dict

import joblib
import mlflow
import mlflow.pyfunc
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("english-emotion-model-service")

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.mlflow.svc:5000")
MLFLOW_MODEL_URI = os.getenv("MLFLOW_MODEL_URI", "")
MLFLOW_MODEL_NAME = os.getenv("MLFLOW_MODEL_NAME", "english-emotion-roberta")
MLFLOW_MODEL_STAGE = os.getenv("MLFLOW_MODEL_STAGE", "Production")
MLFLOW_MODEL_ALIAS = os.getenv("MLFLOW_MODEL_ALIAS", "production")
MLFLOW_TRACKING_USERNAME = os.getenv("MLFLOW_TRACKING_USERNAME")
MLFLOW_TRACKING_PASSWORD = os.getenv("MLFLOW_TRACKING_PASSWORD")
LOCAL_MODEL_PATH = os.getenv("LOCAL_MODEL_PATH", "/opt/model/current")
LOW_CONFIDENCE_THRESHOLD = float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.45"))
REGISTER_LOCAL_MODEL_TO_MLFLOW = os.getenv("REGISTER_LOCAL_MODEL_TO_MLFLOW", "false").lower() == "true"
REGISTER_LOCAL_MODEL_BACKGROUND = os.getenv("REGISTER_LOCAL_MODEL_BACKGROUND", "true").lower() == "true"

SENTIMENT_GROUP = {
    "anger": "negative",
    "disgust": "negative",
    "fear": "negative",
    "sadness": "negative",
    "joy": "positive",
    "love": "positive",
    "optimism": "positive",
    "neutral": "neutral",
    "surprise": "neutral",
}

app = FastAPI(title="english-emotion model-service", root_path="/model")
_model = None
_model_kind = "unloaded"
_model_version = ""
_registration: Dict[str, Any] = {"enabled": REGISTER_LOCAL_MODEL_TO_MLFLOW, "status": "disabled"}


class PredictRequest(BaseModel):
    text: str


def _configure_mlflow() -> None:
    if MLFLOW_TRACKING_USERNAME and MLFLOW_TRACKING_PASSWORD:
        os.environ["MLFLOW_TRACKING_USERNAME"] = MLFLOW_TRACKING_USERNAME
        os.environ["MLFLOW_TRACKING_PASSWORD"] = MLFLOW_TRACKING_PASSWORD
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)


def _load_model() -> None:
    global _model, _model_kind, _model_version
    local_path = Path(LOCAL_MODEL_PATH) if LOCAL_MODEL_PATH else None
    if local_path and local_path.exists():
        if local_path.is_dir() and (local_path / "MLmodel").exists():
            log.info("Loading packaged MLflow pyfunc model from %s", local_path)
            _model = mlflow.pyfunc.load_model(str(local_path))
            _model_kind = "local_mlflow_pyfunc"
            _model_version = f"local:{local_path}"
            return
        if local_path.is_file():
            log.info("Loading local sklearn/joblib model from %s", local_path)
            _model = joblib.load(local_path)
            _model_kind = "joblib"
            _model_version = "local"
            return
        log.warning("LOCAL_MODEL_PATH exists but is not a supported model artifact: %s", local_path)

    _configure_mlflow()
    uri = MLFLOW_MODEL_URI or f"models:/{MLFLOW_MODEL_NAME}/{MLFLOW_MODEL_STAGE}"
    log.info("Loading MLflow pyfunc model from %s", uri)
    _model = mlflow.pyfunc.load_model(uri)
    _model_kind = "mlflow_pyfunc"
    _model_version = uri
    log.info("Model loaded: %s", _model_version)


def _packaged_model_id(model_path: Path) -> str:
    mlmodel = model_path / "MLmodel"
    if not mlmodel.exists():
        return model_path.name
    text = mlmodel.read_text(encoding="utf-8", errors="ignore")
    uuid_match = re.search(r"^model_uuid:\s*(.+)$", text, flags=re.MULTILINE)
    run_match = re.search(r"^run_id:\s*(.+)$", text, flags=re.MULTILINE)
    if uuid_match:
        return uuid_match.group(1).strip().strip("'\"")
    if run_match:
        return run_match.group(1).strip().strip("'\"")
    return str(int(mlmodel.stat().st_mtime))


def _find_registered_version(client: mlflow.tracking.MlflowClient, packaged_model_id: str) -> str:
    try:
        versions = client.search_model_versions(f"name = '{MLFLOW_MODEL_NAME}'")
    except Exception:
        return ""
    for version in versions:
        try:
            tags = dict(version.tags or {})
        except Exception:
            tags = {}
        if tags.get("packaged_model_id") == packaged_model_id:
            return str(version.version)
    return ""


def _promote_version(client: mlflow.tracking.MlflowClient, version: str) -> None:
    client.transition_model_version_stage(
        name=MLFLOW_MODEL_NAME,
        version=version,
        stage=MLFLOW_MODEL_STAGE,
        archive_existing_versions=True,
    )
    try:
        client.set_registered_model_alias(MLFLOW_MODEL_NAME, MLFLOW_MODEL_ALIAS, version)
    except Exception as exc:
        log.warning("Could not set MLflow alias %s: %s", MLFLOW_MODEL_ALIAS, exc)


def _register_local_model() -> None:
    global _registration
    model_path = Path(LOCAL_MODEL_PATH)
    if not (model_path / "MLmodel").exists():
        _registration = {"enabled": True, "status": "skipped", "reason": f"{model_path}/MLmodel not found"}
        return

    _configure_mlflow()
    packaged_model_id = _packaged_model_id(model_path)
    _registration = {"enabled": True, "status": "running", "packaged_model_id": packaged_model_id}
    client = mlflow.tracking.MlflowClient()

    version = _find_registered_version(client, packaged_model_id)
    if version:
        _promote_version(client, version)
        _registration = {
            "enabled": True,
            "status": "already_registered",
            "packaged_model_id": packaged_model_id,
            "model_name": MLFLOW_MODEL_NAME,
            "model_version": version,
        }
        return

    with mlflow.start_run(run_name=f"register-packaged-model-{int(time.time())}") as run:
        mlflow.log_param("packaged_model_id", packaged_model_id)
        mlflow.log_param("packaged_source", str(model_path))
        mlflow.log_artifacts(str(model_path), artifact_path="model")
        result = mlflow.register_model(f"runs:/{run.info.run_id}/model", MLFLOW_MODEL_NAME)
        client.set_model_version_tag(MLFLOW_MODEL_NAME, result.version, "packaged_model_id", packaged_model_id)
        client.set_model_version_tag(MLFLOW_MODEL_NAME, result.version, "packaged_source", str(model_path))
        _promote_version(client, str(result.version))
        _registration = {
            "enabled": True,
            "status": "registered",
            "packaged_model_id": packaged_model_id,
            "run_id": run.info.run_id,
            "model_name": MLFLOW_MODEL_NAME,
            "model_version": str(result.version),
        }


def _register_local_model_safe() -> None:
    global _registration
    try:
        _register_local_model()
    except Exception as exc:
        log.warning("Local model registration failed: %s", exc)
        _registration = {"enabled": True, "status": "failed", "error": str(exc)}


@app.on_event("startup")
def startup() -> None:
    try:
        _load_model()
    except Exception as exc:
        log.warning("Model load failed (%s); service stays healthy but prediction returns 503", exc)
    if REGISTER_LOCAL_MODEL_TO_MLFLOW:
        if REGISTER_LOCAL_MODEL_BACKGROUND:
            threading.Thread(target=_register_local_model_safe, daemon=True).start()
        else:
            _register_local_model_safe()


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "model_loaded": _model is not None,
        "model_kind": _model_kind,
        "model_name": MLFLOW_MODEL_NAME,
        "model_version": _model_version,
        "registration": _registration,
    }


@app.post("/reload")
def reload_model() -> Dict[str, Any]:
    _load_model()
    return health()


def _label_from_sklearn_index(idx: int) -> str:
    classes = getattr(_model, "classes_", None)
    if classes is not None and idx < len(classes):
        return str(classes[idx])
    return str(idx)


def _normalize_output(raw: Any) -> dict:
    if isinstance(raw, list) and raw:
        item = raw[0]
        if isinstance(item, dict):
            return item
    if hasattr(raw, "tolist"):
        raw = raw.tolist()
    if isinstance(raw, list) and raw and isinstance(raw[0], dict):
        return raw[0]
    if isinstance(raw, pd.DataFrame) and not raw.empty:
        return raw.iloc[0].to_dict()
    raise ValueError(f"Unsupported prediction output: {type(raw)}")


def _predict_one(text: str) -> dict:
    if _model_kind == "joblib":
        if hasattr(_model, "predict_proba"):
            proba = _model.predict_proba([text])[0]
            idx = int(proba.argmax())
            return {
                "label": _label_from_sklearn_index(idx),
                "score": float(proba[idx]),
                "probabilities": {_label_from_sklearn_index(i): float(p) for i, p in enumerate(proba)},
            }
        pred = _model.predict([text])[0]
        return {"label": str(pred), "score": 1.0, "probabilities": {str(pred): 1.0}}

    raw = _model.predict(pd.DataFrame({"text": [text]}))
    return _normalize_output(raw)


@app.post("/predict")
def predict(req: PredictRequest) -> Dict[str, Any]:
    if _model is None:
        raise HTTPException(status_code=503, detail="Model is not ready")
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text is empty")

    try:
        result = _predict_one(req.text)
    except Exception as exc:
        log.exception("Prediction failed")
        raise HTTPException(status_code=500, detail=f"prediction failed: {exc}")

    label = str(result.get("label", "unknown"))
    score = float(result.get("score", 0.0))
    probabilities = result.get("probabilities") or {label: score}
    return {
        "label": label,
        "score": score,
        "probabilities": probabilities,
        "sentiment_group": SENTIMENT_GROUP.get(label, "neutral"),
        "low_confidence": score < LOW_CONFIDENCE_THRESHOLD,
        "model_version": _model_version,
    }
