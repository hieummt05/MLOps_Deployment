#!/usr/bin/env python3
"""Teacher-label English emotion candidate rows.

Backends:
- mlflow: load an MLflow pyfunc model from --model-uri or local release artifact.
- hf: load a Hugging Face text-classification pipeline.
- lexicon: deterministic fallback for offline environments.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any, Protocol


LABELS = ("anger", "disgust", "fear", "joy", "love", "neutral", "optimism", "sadness", "surprise")
TEXT_COLUMNS = ("cleaned_text", "text", "comment", "review", "content", "body", "message")
HF_LABEL_MAP = {
    "anger": "anger",
    "disgust": "disgust",
    "fear": "fear",
    "joy": "joy",
    "happiness": "joy",
    "love": "love",
    "neutral": "neutral",
    "optimism": "optimism",
    "sadness": "sadness",
    "sad": "sadness",
    "surprise": "surprise",
}
WEAK_LEXICON = {
    "anger": {"angry", "furious", "rage", "mad", "annoyed", "hate", "awful", "worst"},
    "disgust": {"disgusting", "gross", "nasty", "sickening", "repulsive", "filthy"},
    "fear": {"afraid", "scared", "terrified", "worried", "anxious", "panic", "fear"},
    "joy": {"happy", "glad", "great", "awesome", "funny", "excellent", "delight", "smile"},
    "love": {"love", "loved", "lovely", "adorable", "favorite", "care", "heart"},
    "neutral": {"okay", "fine", "average", "normal", "regular", "standard"},
    "optimism": {"hope", "hopeful", "better", "improve", "promising", "positive"},
    "sadness": {"sad", "sorry", "cry", "depressed", "miss", "lonely", "grief"},
    "surprise": {"wow", "surprised", "unexpected", "shocked", "suddenly", "unbelievable"},
}


class Teacher(Protocol):
    name: str

    def predict(self, texts: list[str]) -> list[dict[str, Any]]:
        ...


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
    text = re.sub(r"@\w+", " USER ", text)
    text = re.sub(r"#", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def canonical_text(row: dict[str, str]) -> str:
    for column in TEXT_COLUMNS:
        if row.get(column, "").strip():
            return row[column].strip()
    return ""


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def margin(probabilities: dict[str, float]) -> float:
    values = sorted(probabilities.values(), reverse=True)
    if len(values) < 2:
        return values[0] if values else 0.0
    return values[0] - values[1]


def normalize_probs(probabilities: dict[str, float]) -> dict[str, float]:
    total = sum(max(0.0, value) for value in probabilities.values())
    if total <= 0:
        return {label: 1.0 / len(LABELS) for label in LABELS}
    return {label: max(0.0, probabilities.get(label, 0.0)) / total for label in LABELS}


class LexiconTeacher:
    name = "lexicon_teacher"

    def predict(self, texts: list[str]) -> list[dict[str, Any]]:
        outputs: list[dict[str, Any]] = []
        for text in texts:
            tokens = set(normalize_text(text).split())
            raw = {label: 0.02 + len(tokens & words) * 0.20 for label, words in WEAK_LEXICON.items()}
            if max(raw.values()) <= 0.02:
                raw["neutral"] = 0.55
            probs = normalize_probs(raw)
            label = max(probs, key=probs.get)
            outputs.append({"label": label, "score": probs[label], "probabilities": probs})
        return outputs


class MLflowTeacher:
    def __init__(self, model_uri: str) -> None:
        import mlflow.pyfunc

        self.name = f"mlflow:{model_uri}"
        self.model = mlflow.pyfunc.load_model(model_uri)

    def predict(self, texts: list[str]) -> list[dict[str, Any]]:
        import pandas as pd

        result = self.model.predict(pd.DataFrame({"text": texts}))
        outputs: list[dict[str, Any]] = []
        for item in result:
            probabilities = {label: float(item.get("probabilities", {}).get(label, 0.0)) for label in LABELS}
            probabilities = normalize_probs(probabilities)
            label = str(item.get("label", max(probabilities, key=probabilities.get)))
            outputs.append({"label": label, "score": float(probabilities.get(label, 0.0)), "probabilities": probabilities})
        return outputs


class HuggingFaceTeacher:
    def __init__(self, model_name: str, device: int) -> None:
        from transformers import pipeline

        self.name = f"hf:{model_name}:device={device}"
        self.pipe = pipeline(
            "text-classification",
            model=model_name,
            tokenizer=model_name,
            top_k=None,
            truncation=True,
            device=device,
        )

    def predict(self, texts: list[str]) -> list[dict[str, Any]]:
        raw_outputs = self.pipe(texts)
        outputs: list[dict[str, Any]] = []
        for raw in raw_outputs:
            probabilities = {label: 0.0 for label in LABELS}
            for item in raw:
                mapped = HF_LABEL_MAP.get(str(item["label"]).lower())
                if mapped:
                    probabilities[mapped] += float(item["score"])
            probabilities = normalize_probs(probabilities)
            label = max(probabilities, key=probabilities.get)
            outputs.append({"label": label, "score": probabilities[label], "probabilities": probabilities})
        return outputs


def latest_release_model_uri() -> str:
    current = Path("deployment/current/release.json")
    if current.exists():
        try:
            return str(json.loads(current.read_text(encoding="utf-8")).get("model_uri", ""))
        except Exception:
            pass
    releases = sorted(Path("deployment/releases").glob("english_emotion__*/release.json"), reverse=True)
    for release_json in releases:
        try:
            release = json.loads(release_json.read_text(encoding="utf-8"))
        except Exception:
            continue
        artifact = str(release.get("artifact_paths", {}).get("model_artifact", ""))
        if artifact and Path(artifact).exists():
            return artifact
        uri = str(release.get("model_uri", ""))
        if uri:
            return uri
    return ""


def build_teacher(args: argparse.Namespace) -> Teacher:
    if args.backend in {"auto", "mlflow"}:
        model_uri = args.model_uri or latest_release_model_uri()
        if model_uri:
            try:
                return MLflowTeacher(model_uri)
            except Exception as exc:
                if args.backend == "mlflow":
                    raise
                print(f"Warning: MLflow teacher unavailable ({model_uri}): {exc}")
    if args.backend in {"auto", "hf"}:
        try:
            device = resolve_device(args.device)
            return HuggingFaceTeacher(args.hf_model, device)
        except Exception as exc:
            if args.backend == "hf":
                raise
            print(f"Warning: Hugging Face teacher unavailable ({args.hf_model}): {exc}")
    return LexiconTeacher()


def resolve_device(device: str) -> int:
    if device != "auto":
        return int(device)
    try:
        import torch

        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            print(f"CUDA available for teacher labeling: device=0 name={name}")
            return 0
    except Exception as exc:
        print(f"Warning: could not inspect CUDA for teacher labeling: {exc}")
    print("CUDA not available for teacher labeling; using CPU device=-1")
    return -1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--backend", choices=["auto", "mlflow", "hf", "lexicon"], default="auto")
    parser.add_argument("--model-uri", default="")
    parser.add_argument("--hf-model", default="j-hartmann/emotion-english-distilroberta-base")
    parser.add_argument("--device", default="auto", help="Hugging Face pipeline device: auto, 0 for first GPU, or -1 for CPU.")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--limit", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_rows(Path(args.input))
    if args.limit:
        rows = rows[: args.limit]
    teacher = build_teacher(args)
    output_rows: list[dict[str, Any]] = []
    fieldnames = list(rows[0].keys()) if rows else []
    extra = [
        "label_name",
        "confidence",
        "label_tier",
        "annotation_method",
        "pred_label",
        "pred_score",
        "probabilities",
        "teacher_margin",
        "teacher_model",
    ]
    for start in range(0, len(rows), args.batch_size):
        batch = rows[start : start + args.batch_size]
        texts = [canonical_text(row) for row in batch]
        predictions = teacher.predict(texts)
        for row, pred in zip(batch, predictions, strict=True):
            probabilities = {label: round(float(pred["probabilities"].get(label, 0.0)), 6) for label in LABELS}
            pred_label = str(pred["label"])
            pred_score = float(pred["score"])
            output = dict(row)
            output["label_name"] = pred_label
            output["confidence"] = f"{pred_score:.6f}"
            output["label_tier"] = "silver"
            output["annotation_method"] = "teacher_model_labeling"
            output["pred_label"] = pred_label
            output["pred_score"] = f"{pred_score:.6f}"
            output["probabilities"] = json.dumps(probabilities, ensure_ascii=False)
            output["teacher_margin"] = f"{margin(probabilities):.6f}"
            output["teacher_model"] = teacher.name
            output_rows.append(output)
    write_rows(Path(args.output), output_rows, fieldnames + [field for field in extra if field not in fieldnames])
    print(f"Teacher backend: {teacher.name}")
    print(f"Labeled rows: {len(output_rows)}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
