"""Immutable, CPU-only online single-label classifier."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
import numpy as np
from fastapi import FastAPI,HTTPException,Query
from pydantic import BaseModel,Field
from inference import Classifier,VERSION,LABELS,ALGORITHMS

tier=os.environ["MODEL_TIER"]
identity=dict(tier=tier,task="single_label_emotion",model_name=f"emotion-{tier}-{VERSION}",
              model_version=VERSION,algorithm=ALGORITHMS[tier])
slots=BoundedSemaphore(1)


@asynccontextmanager
async def lifespan(app):
    app.state.engine=Classifier(tier,Path("/app/artifacts"))
    app.state.engine.predict(["warm up"])
    yield


app=FastAPI(lifespan=lifespan)


@app.get("/livez")
@app.get("/readyz")
def ready():
    return dict(status="ready",**identity)


@app.get("/metadata")
def metadata(project_id:str="default"):
    return dict(version=VERSION,project_id=project_id,**identity)


@app.get("/")
def root():
    return dict(status="operational",model_info=metadata())


@app.post("/predict")
def predict(review:str=Query(min_length=1,max_length=12000),project_id:str="default"):
    if not review.strip():
        raise HTTPException(422,"Blank review")
    if not slots.acquire(blocking=False):
        raise HTTPException(429,"Model busy")
    try:
        start=perf_counter()
        prob=app.state.engine.predict([review])[0]
        if len(prob)!=8 or not np.isfinite(prob).all() or not np.isclose(prob.sum(),1.):
            raise HTTPException(503,"Invalid probability vector")
        emotion=LABELS[prob.argmax()]
        return dict(**identity,emotion=emotion,emotion_labels=[emotion],
                    scores=dict(zip(LABELS,map(float,prob))),confidence=float(prob.max()),
                    confidence_source="uncalibrated_single_label",project_id=project_id,
                    model_info=dict(**metadata(project_id),inference_time_ms=(perf_counter()-start)*1000))
    finally:
        slots.release()


class Review(BaseModel):
    raw_text: str=Field(min_length=1,max_length=12000)


@app.post("/v1/emotions/predict")
def predict_body(review:Review):
    return predict(review.raw_text)
