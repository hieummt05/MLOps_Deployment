import os
import time
from typing import Any, Dict

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_URL = os.getenv("MODEL_URL", "http://model-service:8000")
EVIDENTLY_SERVICE_URL = os.getenv("EVIDENTLY_SERVICE_URL", "http://evidently-service:8085")

app = FastAPI(title="spotify-mlops backend", root_path="/api")


class PredictRequest(BaseModel):
    text: str


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
async def predict(req: PredictRequest) -> Dict[str, Any]:
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text rỗng")

    started = time.time()
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.post(f"{MODEL_URL}/predict", json={"text": req.text})
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"model-service error: {exc}")
        result = r.json()

        try:
            await client.post(
                f"{EVIDENTLY_SERVICE_URL}/iterate",
                json={
                    "text": req.text,
                    "prediction": result.get("label"),
                    "score": result.get("score"),
                    "ts": time.time(),
                },
                timeout=2.0,
            )
        except httpx.HTTPError:
            pass

    result["latency_ms"] = int((time.time() - started) * 1000)
    return result
