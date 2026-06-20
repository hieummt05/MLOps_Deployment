#!/usr/bin/env python3
"""Calibrate the Standard tier's probabilities (Plan: fix confidence sink).

The deployed Standard model (TF-IDF + LogisticRegression) returns max predict_proba
~1.0 on almost every input, so its confidence is useless as an escalation signal in
the Auto-Apply cascade. This wraps the SAME classifier in CalibratedClassifierCV so
the reported confidence reflects real correctness probability, WITHOUT changing the
predicted label distribution much (accuracy preserved). Trained only on
dataset_final/ as required.

Stage 1 (this run): build base + sigmoid + isotonic, evaluate on the 5k test set
(accuracy, macro-F1, mean confidence, ECE) and print confidence on the failing
demo comments. Registration to MLflow is a separate step once a method is chosen.

Run from host .mlops-venv (sklearn 1.7.2 to match serving):
    .mlops-venv/bin/python scripts/calibrate_standard_model.py
"""
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score

LABELS = ["negative", "neutral", "positive"]
L2I = {l: i for i, l in enumerate(LABELS)}
TRAIN = "dataset_final/sentiment_dataset_150k.csv"
TEST = "dataset_final/sentiment_dataset_5k.csv"


def clean_text(v):
    if not isinstance(v, str):
        return ""
    t = v.lower()
    t = re.sub(r"http\S+|www\S+|https\S+", " ", t)
    t = re.sub(r"[^a-zA-Z\s']", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def load(path):
    df = pd.read_csv(path).dropna(subset=["text", "sentiment"])
    df["sentiment"] = df["sentiment"].astype(str).str.lower().str.strip()
    df = df[df["sentiment"].isin(LABELS)]
    df["clean"] = df["text"].map(clean_text)
    df = df[df["clean"] != ""]
    return df


def ece(conf, correct, n_bins=10):
    """Expected Calibration Error."""
    bins = np.linspace(0, 1, n_bins + 1)
    e = 0.0
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.sum():
            e += (m.sum() / len(conf)) * abs(correct[m].mean() - conf[m].mean())
    return e


def base_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1500, class_weight="balanced", n_jobs=4, solver="lbfgs")),
    ])


def calibrated_pipeline(method):
    return Pipeline([
        ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", CalibratedClassifierCV(
            LogisticRegression(max_iter=1500, class_weight="balanced", n_jobs=4, solver="lbfgs"),
            method=method, cv=3)),
    ])


def evaluate(name, pipe, Xtr, ytr, Xte, yte):
    pipe.fit(Xtr, ytr)
    proba = pipe.predict_proba(Xte)
    pred = proba.argmax(1)
    conf = proba.max(1)
    correct = (pred == yte).astype(float)
    acc = accuracy_score(yte, pred)
    f1 = f1_score(yte, pred, average="macro")
    print(f"{name:18} acc={acc:.4f}  macroF1={f1:.4f}  mean_conf={conf.mean():.3f}  "
          f"%conf>=0.95={np.mean(conf >= 0.95)*100:4.1f}  ECE={ece(conf, correct):.4f}")
    return pipe


PROBE = ["App is so bad", "i love this app", "the app is good", "i hate this app", "worst app ever"]


def probe(name, pipe):
    proba = pipe.predict_proba([clean_text(c) for c in PROBE])
    print(f"  [{name}]")
    for c, p in zip(PROBE, proba):
        i = p.argmax()
        print(f"    {c:18} -> {LABELS[i]:8} {p[i]*100:5.1f}%   (n/u/p={p[0]:.2f}/{p[1]:.2f}/{p[2]:.2f})")


def register(pipe, method):
    """Register the calibrated pipeline as a new Sentiment_Standard_Model version
    -> Production. Run with sklearn 1.7.2 + MLFLOW host NodePort (see train_router.py)."""
    import os
    import mlflow, mlflow.sklearn
    from mlflow.tracking import MlflowClient
    name = "Sentiment_Standard_Model"
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:30050"))
    mlflow.set_experiment("standard_calibration")
    with mlflow.start_run(run_name=f"standard_calibrated_{method}") as run:
        mlflow.log_params({"model": "tfidf+logreg+calibrated", "method": method, "skew_fix": "repickled sklearn 1.7.2"})
        mlflow.sklearn.log_model(pipe, "model", registered_model_name=name)
        print("logged run:", run.info.run_id)
    client = MlflowClient()
    latest = max(client.search_model_versions(f"name='{name}'"), key=lambda v: int(v.version))
    client.transition_model_version_stage(name, latest.version, "Production", archive_existing_versions=True)
    print(f"promoted {name} v{latest.version} -> Production")


def main():
    import os
    tr = load(TRAIN)
    te = load(TEST)
    Xtr, ytr = tr["clean"].tolist(), tr["sentiment"].map(L2I).to_numpy()
    Xte, yte = te["clean"].tolist(), te["sentiment"].map(L2I).to_numpy()
    print(f"train={len(tr)}  test={len(te)}\n")
    print("=== metrics on 5k test ===")
    base = evaluate("base (current)", base_pipeline(), Xtr, ytr, Xte, yte)
    sig = evaluate("sigmoid/Platt", calibrated_pipeline("sigmoid"), Xtr, ytr, Xte, yte)
    iso = evaluate("isotonic", calibrated_pipeline("isotonic"), Xtr, ytr, Xte, yte)
    print("\n=== confidence on failing demo comments ===")
    probe("base", base)
    probe("sigmoid", sig)
    probe("isotonic", iso)
    method = os.getenv("REGISTER")
    if method:
        chosen = {"isotonic": iso, "sigmoid": sig}[method]
        print(f"\n=== registering '{method}' (already fit on full 150k train) -> MLflow Production ===")
        register(chosen, method)


if __name__ == "__main__":
    main()
