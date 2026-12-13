"""Fit a demo router on development validation, never on regular/hard test.
Run with PYTHONPATH=backend:<research checkout>/scripts/dataset_v1 and the
research venv. Supply the private development/validation.csv and 15K payload root.
Only numeric parameters (no vocabulary, IDs or reviews) leave the training host.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

from services.bulk_router import DIM, TIERS, choose, counts


def train(validation, models, output):
    import emotion_tier_inference as inf
    with validation.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows or any(r["split"] != "validation" for r in rows):
        raise ValueError("Use validation only")
    texts = [r["raw_text"] for r in rows]
    gold = np.array([[label in r["emotion_labels"].split(";") for label in inf.LABELS]
                     for r in rows])
    oracle = np.full(len(rows), "", dtype="<U5")
    for tier in TIERS:
        engine = inf.Engine(models / tier / "payload")
        mask = inf.decode(engine.probabilities(texts), engine.threshold)
        exact = (mask == gold).all(axis=1)
        oracle[exact & (oracle == "")] = tier
        print(tier, "exact matches:", int(exact.sum()), flush=True)
    # Do not pretend VIP was right if every model got a row wrong.
    keep = np.flatnonzero(oracle != "")
    y = oracle[keep]
    print("Cheapest exact tier:", dict(Counter(y)), "excluded:", len(rows) - len(keep))
    if set(y) != set(TIERS):
        raise ValueError("Missing oracle class")
    groups = [rows[i]["duplicate_group_id"] or rows[i]["review_id"] for i in keep]
    x = csr_matrix(np.array([[c[j] for j in range(DIM)] for c in
                             (counts(texts[i]) for i in keep)], dtype=float))
    pipe = make_pipeline(TfidfTransformer(sublinear_tf=True),
                         LogisticRegression(class_weight="balanced", C=2, max_iter=500))
    cv = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    pred = cross_val_predict(pipe, x, y, cv=cv.split(x, y, groups))
    print("Development OOF only: accuracy", float(np.mean(pred == y)),
          "macro_f1", f1_score(y, pred, average="macro"), "routes", dict(Counter(pred)))
    pipe.fit(x, y)
    tf, clf = pipe[0], pipe[1]
    obj = {"version": "bulk-15k-v1", "idf": tf.idf_.round(9).tolist(),
           "classes": {t: {"weights": w.round(9).tolist(), "bias": float(b)}
                       for t, w, b in zip(clf.classes_, clf.coef_, clf.intercept_)}}
    if [choose(obj, texts[i]) for i in keep] != pipe.predict(x).tolist():
        raise ValueError("Serving parity check failed")
    output.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ["validation", "models", "output"]:
        p.add_argument(name, type=Path)
    train(**vars(p.parse_args()))
