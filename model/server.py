import logging
import os
from typing import Any, Dict

import joblib
import mlflow
import mlflow.sklearn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("model-service")

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.mlflow.svc:5000")
MLFLOW_MODEL_NAME = os.getenv("MLFLOW_MODEL_NAME", "spotify-sentiment")
MLFLOW_MODEL_STAGE = os.getenv("MLFLOW_MODEL_STAGE", "Production")
# Tuần 8: MLflow tự dựng + MinIO. server.py chỉ cần MLFLOW_S3_ENDPOINT_URL +
# AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY trong env (đã đẩy bằng envFrom Secret).
MLFLOW_TRACKING_USERNAME = os.getenv("MLFLOW_TRACKING_USERNAME")  # còn lại để tương thích DagsHub
MLFLOW_TRACKING_PASSWORD = os.getenv("MLFLOW_TRACKING_PASSWORD")
LOCAL_MODEL_PATH = os.getenv("LOCAL_MODEL_PATH")  # fallback khi MLflow không sẵn sàng

LABEL_MAP = {0: "negative", 1: "positive"}

app = FastAPI(title="spotify-mlops model-service", root_path="/model")
_model = None


def _load_model():
    global _model
    if LOCAL_MODEL_PATH and os.path.exists(LOCAL_MODEL_PATH):
        log.info("Loading local model from %s", LOCAL_MODEL_PATH)
        _model = joblib.load(LOCAL_MODEL_PATH)
        return
    if MLFLOW_TRACKING_USERNAME and MLFLOW_TRACKING_PASSWORD:
        os.environ["MLFLOW_TRACKING_USERNAME"] = MLFLOW_TRACKING_USERNAME
        os.environ["MLFLOW_TRACKING_PASSWORD"] = MLFLOW_TRACKING_PASSWORD
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    uri = f"models:/{MLFLOW_MODEL_NAME}/{MLFLOW_MODEL_STAGE}"
    log.info("Loading model from %s", uri)
    _model = mlflow.sklearn.load_model(uri)
    log.info("Model loaded")


class PredictRequest(BaseModel):
    text: str


@app.on_event("startup")
def startup() -> None:
    try:
        _load_model()
    except Exception as exc:
        log.warning("Không load được model từ MLflow (%s); chạy ở chế độ fallback", exc)


@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/reload")
def reload_model() -> Dict[str, Any]:
    _load_model()
    return {"status": "reloaded"}


def _label_of(idx: int) -> str:
    classes = getattr(_model, "classes_", None)
    if classes is not None and idx < len(classes):
        return str(classes[idx])
    return LABEL_MAP.get(idx, str(idx))


@app.post("/predict")
def predict(req: PredictRequest) -> Dict[str, Any]:
    if _model is None:
        raise HTTPException(status_code=503, detail="Model chưa sẵn sàng")
    text = req.text
    try:
        proba = _model.predict_proba([text])[0]
        idx = int(proba.argmax())
        return {
            "label": _label_of(idx),
            "score": float(proba[idx]),
            "probabilities": {_label_of(i): float(p) for i, p in enumerate(proba)},
        }
    except AttributeError:
        pred = _model.predict([text])[0]
        return {"label": str(pred), "score": 1.0}
