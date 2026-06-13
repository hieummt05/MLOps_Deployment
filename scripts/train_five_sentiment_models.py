#!/usr/bin/env python3
"""Train the five local sentiment tiers and write artifacts to deployment/current."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.naive_bayes import ComplementNB
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline

import lightgbm as lgb
import torch
from torch.optim import AdamW
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer


LABELS = ["negative", "neutral", "positive"]
LABEL_TO_ID = {label: idx for idx, label in enumerate(LABELS)}
ID_TO_LABEL = {idx: label for label, idx in LABEL_TO_ID.items()}

TIERS = {
    "Sentiment_Basic_Model": "ComplementNB",
    "Sentiment_Standard_Model": "LogisticRegression",
    "Sentiment_Pro_Model": "LightGBM",
    "Sentiment_Premium_Model": "MLPClassifier",
    "Sentiment_Vip_Model": "DistilBERT",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.lower()
    text = re.sub(r"http\S+|www\S+|https\S+", " ", text)
    text = re.sub(r"[^a-zA-Z\s']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_split(path: Path, limit: int = 0) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"text", "sentiment"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"{path} missing columns: {sorted(missing)}")
    df = df.dropna(subset=["text", "sentiment"]).copy()
    df["sentiment"] = df["sentiment"].astype(str).str.lower().str.strip()
    df = df[df["sentiment"].isin(LABELS)].copy()
    df["clean_text"] = df["text"].map(clean_text)
    df = df[df["clean_text"] != ""].copy()
    if limit and len(df) > limit:
        df = (
            df.groupby("sentiment", group_keys=False)
            .apply(lambda part: part.sample(min(len(part), max(1, limit // len(LABELS))), random_state=42))
            .sample(frac=1, random_state=42)
            .reset_index(drop=True)
        )
    return df.reset_index(drop=True)


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, duration_sec: float) -> dict[str, Any]:
    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(LABELS))),
        target_names=LABELS,
        output_dict=True,
        zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted")),
        "train_duration_sec": float(duration_sec),
        "classification_report": report,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(range(len(LABELS)))).tolist(),
    }


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def classic_pipeline(model_name: str) -> Pipeline:
    if model_name == "Sentiment_Basic_Model":
        vectorizer = TfidfVectorizer(max_features=12000, ngram_range=(1, 1), min_df=2, sublinear_tf=True)
        clf = ComplementNB(alpha=0.5)
    elif model_name == "Sentiment_Standard_Model":
        vectorizer = TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        clf = LogisticRegression(max_iter=1500, class_weight="balanced", n_jobs=4, solver="lbfgs")
    elif model_name == "Sentiment_Pro_Model":
        vectorizer = TfidfVectorizer(max_features=60000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        clf = lgb.LGBMClassifier(
            objective="multiclass",
            num_class=len(LABELS),
            n_estimators=350,
            learning_rate=0.08,
            num_leaves=63,
            subsample=0.9,
            colsample_bytree=0.9,
            class_weight="balanced",
            random_state=42,
            n_jobs=4,
            verbose=-1,
        )
    elif model_name == "Sentiment_Premium_Model":
        vectorizer = TfidfVectorizer(max_features=12000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        clf = MLPClassifier(
            hidden_layer_sizes=(128, 64),
            activation="relu",
            alpha=1e-4,
            batch_size=256,
            learning_rate_init=1e-3,
            max_iter=20,
            early_stopping=True,
            n_iter_no_change=5,
            random_state=42,
            verbose=False,
        )
    else:
        raise ValueError(f"Unsupported classic model: {model_name}")
    return Pipeline([("tfidf", vectorizer), ("clf", clf)])


def train_classic(model_name: str, train_df: pd.DataFrame, test_df: pd.DataFrame, model_dir: Path) -> dict[str, Any]:
    print(f"\n=== Training {model_name} ({TIERS[model_name]}) ===", flush=True)
    x_train = train_df["clean_text"].tolist()
    y_train = train_df["sentiment"].map(LABEL_TO_ID).to_numpy()
    x_test = test_df["clean_text"].tolist()
    y_test = test_df["sentiment"].map(LABEL_TO_ID).to_numpy()

    start = time.time()
    pipeline = classic_pipeline(model_name)
    pipeline.fit(x_train, y_train)
    duration = time.time() - start
    preds = pipeline.predict(x_test)
    metrics = evaluate_predictions(y_test, preds, duration)

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, model_dir / "model.joblib")
    save_json(model_dir / "metadata.json", metadata_payload(model_name, metrics, len(train_df), len(test_df), "model.joblib"))
    save_json(model_dir / "classification_report.json", metrics["classification_report"])
    print(
        f"{model_name}: accuracy={metrics['accuracy']:.4f} macro_f1={metrics['macro_f1']:.4f} "
        f"time={duration:.1f}s",
        flush=True,
    )
    return metadata_payload(model_name, metrics, len(train_df), len(test_df), f"models/{model_name}/model.joblib")


class TextDataset(Dataset):
    def __init__(self, texts: list[str], labels: np.ndarray, tokenizer: Any, max_length: int) -> None:
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, index: int) -> dict[str, torch.Tensor]:
        encoded = self.tokenizer(
            self.texts[index],
            truncation=True,
            padding="max_length",
            max_length=self.max_length,
            return_tensors="pt",
        )
        return {
            "input_ids": encoded["input_ids"].squeeze(0),
            "attention_mask": encoded["attention_mask"].squeeze(0),
            "labels": torch.tensor(int(self.labels[index]), dtype=torch.long),
        }


def train_distilbert(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    model_dir: Path,
    epochs: int,
    batch_size: int,
    max_length: int,
) -> dict[str, Any]:
    model_name = "Sentiment_Vip_Model"
    print(f"\n=== Training {model_name} ({TIERS[model_name]}) ===", flush=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"DistilBERT device: {device}", flush=True)

    tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")
    model = AutoModelForSequenceClassification.from_pretrained(
        "distilbert-base-uncased",
        num_labels=len(LABELS),
        id2label=ID_TO_LABEL,
        label2id=LABEL_TO_ID,
    )
    model.to(device)

    train_labels = train_df["sentiment"].map(LABEL_TO_ID).to_numpy()
    test_labels = test_df["sentiment"].map(LABEL_TO_ID).to_numpy()
    train_dataset = TextDataset(train_df["clean_text"].tolist(), train_labels, tokenizer, max_length)
    test_dataset = TextDataset(test_df["clean_text"].tolist(), test_labels, tokenizer, max_length)
    pin_memory = device.type == "cuda"
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0, pin_memory=pin_memory)
    test_loader = DataLoader(test_dataset, batch_size=batch_size * 2, shuffle=False, num_workers=0, pin_memory=pin_memory)
    optimizer = AdamW(model.parameters(), lr=2e-5)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")

    start = time.time()
    step = 0
    model.train()
    for epoch in range(epochs):
        running_loss = 0.0
        for batch in train_loader:
            step += 1
            optimizer.zero_grad(set_to_none=True)
            input_ids = batch["input_ids"].to(device, non_blocking=True)
            attention_mask = batch["attention_mask"].to(device, non_blocking=True)
            labels = batch["labels"].to(device, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda"):
                output = model(input_ids=input_ids, attention_mask=attention_mask, labels=labels)
                loss = output.loss
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            running_loss += float(loss.detach().cpu())
            if step % 250 == 0:
                avg_loss = running_loss / 250
                running_loss = 0.0
                print(f"DistilBERT epoch {epoch + 1}/{epochs} step {step}/{len(train_loader) * epochs} loss={avg_loss:.4f}", flush=True)
        gc.collect()
        if device.type == "cuda":
            torch.cuda.empty_cache()

    duration = time.time() - start
    preds: list[int] = []
    model.eval()
    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch["input_ids"].to(device, non_blocking=True)
            attention_mask = batch["attention_mask"].to(device, non_blocking=True)
            with torch.amp.autocast("cuda", enabled=device.type == "cuda"):
                logits = model(input_ids=input_ids, attention_mask=attention_mask).logits
            preds.extend(torch.argmax(logits, dim=1).detach().cpu().numpy().tolist())

    metrics = evaluate_predictions(test_labels, np.array(preds), duration)
    hf_dir = model_dir / "hf_model"
    model_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(hf_dir)
    tokenizer.save_pretrained(hf_dir)
    save_json(model_dir / "metadata.json", metadata_payload(model_name, metrics, len(train_df), len(test_df), "hf_model"))
    save_json(model_dir / "classification_report.json", metrics["classification_report"])
    print(
        f"{model_name}: accuracy={metrics['accuracy']:.4f} macro_f1={metrics['macro_f1']:.4f} "
        f"time={duration:.1f}s",
        flush=True,
    )
    return metadata_payload(model_name, metrics, len(train_df), len(test_df), f"models/{model_name}/hf_model")


def metadata_payload(model_name: str, metrics: dict[str, Any], train_rows: int, test_rows: int, artifact_path: str) -> dict[str, Any]:
    return {
        "model_name": model_name,
        "algorithm": TIERS[model_name],
        "labels": LABELS,
        "label_to_id": LABEL_TO_ID,
        "train_rows": train_rows,
        "test_rows": test_rows,
        "artifact_path": artifact_path,
        "metrics": {
            "accuracy": metrics["accuracy"],
            "macro_f1": metrics["macro_f1"],
            "weighted_f1": metrics["weighted_f1"],
            "train_duration_sec": metrics["train_duration_sec"],
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", default="dataset_final/sentiment_dataset_150k.csv")
    parser.add_argument("--test", default="dataset_final/sentiment_dataset_5k.csv")
    parser.add_argument("--output", default="deployment/current")
    parser.add_argument("--tiers", nargs="+", default=list(TIERS.keys()), choices=list(TIERS.keys()))
    parser.add_argument("--train-limit", type=int, default=0, help="Optional balanced train row limit for quick smoke tests.")
    parser.add_argument("--vip-epochs", type=int, default=1)
    parser.add_argument("--vip-batch-size", type=int, default=8)
    parser.add_argument("--vip-max-length", type=int, default=128)
    parser.add_argument("--clean-output", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output)
    if args.clean_output and output_dir.exists():
        shutil.rmtree(output_dir)
    (output_dir / "models").mkdir(parents=True, exist_ok=True)

    train_path = Path(args.train)
    test_path = Path(args.test)
    train_df = load_split(train_path, args.train_limit)
    test_df = load_split(test_path)
    print(f"Train rows: {len(train_df)} from {train_path}", flush=True)
    print(f"Test rows: {len(test_df)} from {test_path}", flush=True)

    catalog_path = output_dir / "model_catalog.json"
    if catalog_path.exists() and not args.clean_output:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        catalog["train_dataset"] = str(train_path)
        catalog["test_dataset"] = str(test_path)
        catalog["train_sha256"] = sha256_file(train_path)
        catalog["test_sha256"] = sha256_file(test_path)
        existing_rows = {row["model_name"]: row for row in catalog.get("models", [])}
    else:
        existing_rows = {}
        catalog = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "train_dataset": str(train_path),
        "test_dataset": str(test_path),
        "train_sha256": sha256_file(train_path),
        "test_sha256": sha256_file(test_path),
        "default_model": "Sentiment_Standard_Model",
        "models": [],
        }

    for tier in args.tiers:
        model_dir = output_dir / "models" / tier
        if tier == "Sentiment_Vip_Model":
            row = train_distilbert(train_df, test_df, model_dir, args.vip_epochs, args.vip_batch_size, args.vip_max_length)
        else:
            row = train_classic(tier, train_df, test_df, model_dir)
        existing_rows[tier] = row
        catalog["models"] = [existing_rows[name] for name in TIERS if name in existing_rows]
        save_json(output_dir / "model_catalog.json", catalog)

    save_json(output_dir / "model_catalog.json", catalog)
    save_json(output_dir / "dataset_manifest.json", {
        "train_dataset": str(train_path),
        "test_dataset": str(test_path),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "train_sha256": catalog["train_sha256"],
        "test_sha256": catalog["test_sha256"],
    })
    print(f"\nArtifacts written to {output_dir}", flush=True)


if __name__ == "__main__":
    main()
