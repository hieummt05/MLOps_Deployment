#!/usr/bin/env python3
"""Minimal FastAPI wrapper for the current deployment artifacts."""

from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path

import joblib
import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parents[1]
DEPLOYMENT_ROOT = ROOT / "deployment" / "current"


def clean_text(text: str) -> str:
    return " ".join((text or "").replace("\r", " ").replace("\n", " ").split()).strip()


class PredictRequest(BaseModel):
    text: str = Field(..., description="Raw Vietnamese review text.")


class PredictResponse(BaseModel):
    raw_text: str
    cleaned_text: str
    sentiment: str
    user_need: str


@lru_cache(maxsize=1)
def load_models() -> dict[str, object]:
    return {
        "sentiment": joblib.load(DEPLOYMENT_ROOT / "models" / "sentiment" / "model.joblib"),
        "user_need": joblib.load(DEPLOYMENT_ROOT / "models" / "user_need" / "model.joblib"),
    }


app = FastAPI(
    title="Current Deployment API",
    description="Manual-serving wrapper for the selected sentiment and user_need models.",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    load_models()
    return {
        "status": "ok",
        "sentiment_model": "loaded",
        "user_need_model": "loaded",
    }


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    models = load_models()
    cleaned = clean_text(req.text)
    sentiment = models["sentiment"].predict([cleaned])[0]
    user_need = models["user_need"].predict([cleaned])[0]
    return PredictResponse(
        raw_text=req.text,
        cleaned_text=cleaned,
        sentiment=sentiment,
        user_need=user_need,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind.")
    parser.add_argument("--port", type=int, default=8010, help="Port to bind.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
