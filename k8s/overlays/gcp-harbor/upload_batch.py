"""Short-lived, single-use feature batches. The original CSV never reaches disk."""
import hashlib
import hmac
import json
from pathlib import Path
import re
import shutil
import sys
from threading import Lock
from time import time
import unicodedata
from uuid import uuid4

from fastapi import HTTPException
import numpy as np
from scipy import sparse


LABELS = ("joy", "sadness", "fear", "anger", "disgust", "surprise", "contempt", "no_emotion")
LOCK = Lock()
TTL = 3600


def valid_id(value):
    return isinstance(value, str) and re.fullmatch("upload_[a-f0-9]{32}", value) is not None


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select_rows(index, base, rows):
    if not index.exists():
        raise HTTPException(503, "Upload screening unavailable")
    data = index.read_bytes()
    if data[:32].hex() != base or len(data) % 32 or len(data) < 50000 * 32:
        raise HTTPException(503, "Invalid membership index")
    known = {data[i:i+32] for i in range(64, len(data), 32)}
    accepted = []
    for _, text, label in rows:
        key = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
        token = hmac.digest(data[32:64], key.encode(), "sha256")
        if token not in known:
            accepted.append((text, label))
            known.add(token)
    if not accepted:
        raise HTTPException(422, "No new reviews after excluding duplicates and protected splits.")
    return accepted


ARTIFACTS = Path("/app/artifacts")
if "/app" not in sys.path:
    sys.path.append("/app")


def encode(t, texts, spec):
    from inference import Classifier
    root = ARTIFACTS
    if digest(root / t / spec[3]) != spec[-1]:
        raise ValueError("Encoder checksum mismatch")
    engine = Classifier(t, root, "cpu")
    if t == "basic":
        return engine.model[0].transform(texts).tocsr()
    head = engine.model.head if t == "pro" else engine.model.classifier
    chunks = []
    def capture(_, inputs):
        chunks.append(inputs[0].detach().cpu().numpy().copy())
    hook = head.register_forward_pre_hook(capture)
    try:
        prob = np.concatenate([engine.predict(texts[i:i+16]) for i in range(0, len(texts), 16)])
    finally:
        hook.remove()
    x = np.concatenate(chunks)
    logits = x @ head.weight.detach().numpy().T + head.bias.detach().numpy()
    z = np.exp(logits - logits.max(1, keepdims=True))
    np.testing.assert_allclose(z / z.sum(1, keepdims=True), prob, rtol=2e-4, atol=2e-5)
    return x


def scope(body):
    return {k: body[k] for k in ("project_id", "tier", "user_id", "user")}


def purge(staging):
    for old in staging.glob("upload_*"):
        if old.stat().st_mtime < time() - TTL:
            shutil.rmtree(old)


def preview(root, base, specs, body):
    if not LOCK.acquire(blocking=False):
        raise HTTPException(429, "Another preview is running. Retry shortly.")
    try:
        t = body["tier"]
        if t not in specs or not 1 <= len(body["rows"]) <= body["total"] <= 250:
            raise HTTPException(422, "Invalid upload request.")
        rows = select_rows(root / "upload.index", base, body["rows"])
        staging = root / "previews"
        staging.mkdir(mode=0o700, exist_ok=True)
        purge(staging)
        if len(list(staging.iterdir())) >= 100:
            raise HTTPException(429, "Preview limit reached. Retry in one hour.")
        x = encode(t, [text for text, _ in rows], specs[t])
        y = np.array([label for _, label in rows], dtype=np.int8)
        source = "upload_" + uuid4().hex
        folder = staging / source
        folder.mkdir(mode=0o700)
        path = folder / "extra.npz"
        if t == "basic":
            np.savez_compressed(path, y=y, data=x.data, indices=x.indices, indptr=x.indptr)
        else:
            np.savez_compressed(path, y=y, x=x)
        info = dict(file_sha=body["file_sha"], feature_sha=digest(path),
                    total=body["total"], accepted=len(y), duplicates=body["total"]-len(body["rows"]),
                    excluded=len(body["rows"])-len(y),
                    counts=dict(zip(LABELS, np.bincount(y, minlength=8).tolist())))
        expires = int(time()) + TTL
        (folder / "preview.json").write_text(json.dumps(dict(scope=scope(body), expires=expires, info=info)))
        return dict(source=source, expires=expires, **info)
    finally:
        LOCK.release()


def claim(root, body, target):
    source = body["data_source"]
    if not valid_id(source):
        raise HTTPException(422, "Invalid upload ID.")
    with LOCK:
        folder = root / "previews" / source
        path = folder / "preview.json"
        if path.exists():
            meta = json.loads(path.read_text())
            if meta["expires"] > time() and meta["scope"] == scope(body):
                info = meta["info"]
                if digest(folder / "extra.npz") != info["feature_sha"]:
                    raise HTTPException(422, "Invalid batch checksum. Validate again.")
                folder.rename(target)
                return info
    raise HTTPException(410, "Preview expired, already used or changed workspace/tier. Validate again.")


def extra(t, folder):
    request = json.loads((folder / "request.json").read_text())
    info = request.get("upload")
    if not info:
        if request.get("data_source") != "validated_50k_plus_100":
            raise ValueError("Unrecognized batch")
        return None
    path = folder / "extra.npz"
    n = info["accepted"]
    if not 1 <= n <= 250 or digest(path) != info["feature_sha"] or request["tier"] != t:
        raise ValueError("Batch identity mismatch")
    with np.load(path, allow_pickle=False) as z:
        y = z["y"]
        if y.shape != (n,) or y.min() < 0 or y.max() >= 8:
            raise ValueError("Invalid labels")
        if t == "basic":
            x = sparse.csr_matrix((z["data"], z["indices"], z["indptr"]), shape=(n, 131072))
            x.check_format(full_check=True)
            values = x.data
        else:
            values = x = z["x"]
            if x.shape != (n, {"pro": 64, "vip": 768}[t]):
                raise ValueError("Invalid features")
        if not np.isfinite(values).all():
            raise ValueError("Invalid feature values")
        return x, y
