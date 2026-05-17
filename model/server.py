from __future__ import annotations

import logging
import os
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
MLFLOW_TRACKING_USERNAME = os.getenv("MLFLOW_TRACKING_USERNAME")
MLFLOW_TRACKING_PASSWORD = os.getenv("MLFLOW_TRACKING_PASSWORD")
LOCAL_MODEL_PATH = os.getenv("LOCAL_MODEL_PATH")
LOW_CONFIDENCE_THRESHOLD = float(os.getenv("LOW_CONFIDENCE_THRESHOLD", "0.45"))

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


class PredictRequest(BaseModel):
    text: str


def _configure_mlflow() -> None:
    if MLFLOW_TRACKING_USERNAME and MLFLOW_TRACKING_PASSWORD:
        os.environ["MLFLOW_TRACKING_USERNAME"] = MLFLOW_TRACKING_USERNAME
        os.environ["MLFLOW_TRACKING_PASSWORD"] = MLFLOW_TRACKING_PASSWORD
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)


def _load_model() -> None:
    global _model, _model_kind, _model_version
    if LOCAL_MODEL_PATH and os.path.exists(LOCAL_MODEL_PATH):
        log.info("Loading local sklearn/joblib model from %s", LOCAL_MODEL_PATH)
        _model = joblib.load(LOCAL_MODEL_PATH)
        _model_kind = "joblib"
        _model_version = "local"
        return

    _configure_mlflow()
    uri = MLFLOW_MODEL_URI or f"models:/{MLFLOW_MODEL_NAME}/{MLFLOW_MODEL_STAGE}"
    log.info("Loading MLflow pyfunc model from %s", uri)
    _model = mlflow.pyfunc.load_model(uri)
    _model_kind = "mlflow_pyfunc"
    _model_version = uri
    log.info("Model loaded: %s", _model_version)


@app.on_event("startup")
def startup() -> None:
    try:
        _load_model()
    except Exception as exc:
        log.warning("Model load failed (%s); service stays healthy but prediction returns 503", exc)


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "model_loaded": _model is not None,
        "model_kind": _model_kind,
        "model_name": MLFLOW_MODEL_NAME,
        "model_version": _model_version,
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
