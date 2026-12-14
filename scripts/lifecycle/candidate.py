"""Basic-only image overlay. Use trusted V1 runtime, replace numeric weights only."""
from contextlib import asynccontextmanager
from pathlib import Path
import hashlib

import numpy as np
import app as serving
from inference import Classifier

app = serving.app
root = Path("/app")
version = (root/"release.txt").read_text().strip()
if serving.tier != "basic" or not version.startswith("basic-demo-v"):
    raise RuntimeError("This release is Basic-only")
serving.VERSION = version
serving.identity.update(model_version=version, model_name="Basic-Emotion-15k-Demo")


@asynccontextmanager
async def load_model(application):
    engine = Classifier("basic",root/"artifacts")
    tf,clf = engine.model[1].steps
    with np.load(root/"weights.npz",allow_pickle=False) as weights:
        tf[1].idf_ = weights["idf"]
        clf[1].coef_ = weights["coef"]
        clf[1].intercept_ = weights["bias"]
    serving.identity["weights_sha256"] = hashlib.sha256((root/"weights.npz").read_bytes()).hexdigest()
    output = engine.predict(["Great app"])
    if output.shape!=(1,8) or not np.isfinite(output).all():
        raise ValueError("Invalid probabilities")
    application.state.engine = engine
    yield


app.router.lifespan_context = load_model
