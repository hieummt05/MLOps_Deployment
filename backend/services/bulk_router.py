"""Bulk-only, stateless inference for a three-way text classifier."""
from collections import Counter
from contextlib import asynccontextmanager
from hashlib import blake2s
import json
from math import log, sqrt
import os
from pathlib import Path
import re

from fastapi import FastAPI, Query

TIERS = ("basic", "pro", "vip")
DIM = 8192


def counts(text):
    words = re.findall(r"[\w']+|[!?]", text.casefold())
    features = words + [a + " " + b for a, b in zip(words, words[1:])]
    return Counter(int.from_bytes(blake2s(f.encode(), digest_size=4).digest(), "little") % DIM
                   for f in features)


def choose(model, text):
    values = {i: (1 + log(n)) * model["idf"][i] for i, n in counts(text).items()}
    norm = sqrt(sum(v*v for v in values.values())) or 1
    scores = {tier: row["bias"] + sum(row["weights"][i] * v for i, v in values.items()) / norm
              for tier, row in model["classes"].items()}
    return max(scores, key=scores.get)


@asynccontextmanager
async def lifespan(app):
    model = json.loads(Path(os.environ["ROUTER_WEIGHTS"]).read_text())
    if (set(model["classes"]) != set(TIERS) or len(model["idf"]) != DIM or
            any(len(row["weights"]) != DIM for row in model["classes"].values())):
        raise ValueError("Incompatible router weights")
    app.state.model = model
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/readyz")
def ready():
    return {"version": app.state.model["version"]}


@app.post("/predict")
def predict(review: str = Query(min_length=1, max_length=12000)):
    model = app.state.model
    return {"tier": choose(model, review), "router_version": model["version"]}
