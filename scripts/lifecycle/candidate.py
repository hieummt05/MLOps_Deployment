"""Tier-specific image overlay. Use trusted V1 runtime, replace numeric weights only."""

from contextlib import asynccontextmanager
from pathlib import Path
import hashlib

import numpy as np
import app as serving
from inference import Classifier

app = serving.app
root = Path("/app")
version = (root / "release.txt").read_text().strip()
tier = (root / "tier.txt").read_text().strip()
if (
    tier not in ("basic", "pro", "vip")
    or serving.tier != tier
    or not version.startswith("single-50k-v")
):
    raise RuntimeError("Unexpected tier/version")
serving.VERSION = version
serving.identity.update(model_version=version, model_name="Emotion-50K-" + tier)


@asynccontextmanager
async def load_model(application):
    engine = Classifier(tier, root / "artifacts")
    with np.load(root / "weights.npz", allow_pickle=False) as weights:
        w, b = weights["coef"], weights["bias"]
        if b.shape != (8,) or not np.isfinite(w).all() or not np.isfinite(b).all():
            raise ValueError("Bad head")
        if tier == "basic":
            tf, clf = engine.model[1].steps
            if (
                w.shape != clf[1].coef_.shape
                or weights["idf"].shape != tf[1].idf_.shape
            ):
                raise ValueError("Bad Basic dimensions")
            tf[1].idf_ = weights["idf"]
            clf[1].coef_ = w
            clf[1].intercept_ = b
        else:
            import torch

            head = engine.model.head if tier == "pro" else engine.model.classifier
            if w.shape != tuple(head.weight.shape):
                raise ValueError("Wrong architecture")
            with torch.no_grad():
                head.weight.copy_(torch.from_numpy(w))
                head.bias.copy_(torch.from_numpy(b))
    serving.identity["weights_sha256"] = hashlib.sha256(
        (root / "weights.npz").read_bytes()
    ).hexdigest()
    output = engine.predict(["Great app"])
    if output.shape != (1, 8) or not np.isfinite(output).all():
        raise ValueError("Invalid probabilities")
    application.state.engine = engine
    yield


app.router.lifespan_context = load_model
