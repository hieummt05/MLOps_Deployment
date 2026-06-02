#!/usr/bin/env python3
"""Train a TF-IDF baseline for the English emotion dataset and write reports."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_pipeline(max_features: int) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    max_features=max_features,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    solver="lbfgs",
                ),
            ),
        ]
    )


def summarize_predictions(rows: list[dict]) -> dict:
    by_pred = Counter(row["pred_label"] for row in rows)
    by_source_pred = Counter((row["source_platform"], row["pred_label"]) for row in rows)
    by_source = Counter(row["source_platform"] for row in rows)
    return {
        "predicted_emotions": dict(sorted(by_pred.items())),
        "source_counts": dict(sorted(by_source.items())),
        "source_emotion_counts": {
            f"{source}:{label}": count
            for (source, label), count in sorted(by_source_pred.items())
        },
    }


def write_predictions(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "source_platform",
        "source_dataset",
        "source_split",
        "text",
        "true_label",
        "pred_label",
        "pred_score",
        "probabilities",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown_report(path: Path, metrics: dict, prediction_summary: dict, predictions_path: Path, model_path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# English Emotion Baseline Report\n\n")
        handle.write("- Model: `TF-IDF(1,2) + LogisticRegression(class_weight=balanced)`\n")
        handle.write(f"- Model file: `{model_path}`\n")
        handle.write(f"- Predictions: `{predictions_path}`\n")
        handle.write(f"- Train size: `{metrics['train_size']}`\n")
        handle.write(f"- Test size: `{metrics['test_size']}`\n")
        handle.write(f"- Accuracy: `{metrics['accuracy']:.4f}`\n")
        handle.write(f"- Macro-F1: `{metrics['macro_f1']:.4f}`\n")
        handle.write(f"- Weighted-F1: `{metrics['weighted_f1']:.4f}`\n\n")

        handle.write("## Label counts\n\n")
        handle.write("| Label | Train | Test |\n|---|---:|---:|\n")
        labels = sorted(set(metrics["train_label_counts"]) | set(metrics["test_label_counts"]))
        for label in labels:
            handle.write(
                f"| `{label}` | {metrics['train_label_counts'].get(label, 0)} | "
                f"{metrics['test_label_counts'].get(label, 0)} |\n"
            )

        handle.write("\n## Predicted emotion distribution\n\n")
        handle.write("| Emotion | Rows |\n|---|---:|\n")
        for label, count in prediction_summary["predicted_emotions"].items():
            handle.write(f"| `{label}` | {count} |\n")

        handle.write("\n## Source distribution\n\n")
        handle.write("| Source | Rows |\n|---|---:|\n")
        for source, count in prediction_summary["source_counts"].items():
            handle.write(f"| `{source}` | {count} |\n")

        handle.write("\n## Notes\n\n")
        handle.write("- This baseline is intentionally lightweight for reproducibility.\n")
        handle.write("- Use transformer fine-tuning for the main paper result.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--text-column", default="cleaned_text")
    parser.add_argument("--label-column", default="label_name")
    parser.add_argument("--split-column", default="source_split")
    parser.add_argument("--model-dir", default="model/artifacts/english_emotion_baseline")
    parser.add_argument("--report-dir", default="docs/reports/english_emotion_baseline")
    parser.add_argument("--max-features", type=int, default=30000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [
        row
        for row in read_rows(Path(args.input))
        if row.get(args.text_column, "").strip() and row.get(args.label_column, "").strip()
    ]
    train_rows = [row for row in rows if row.get(args.split_column) == "train"]
    test_rows = [row for row in rows if row.get(args.split_column) == "test"]
    if not train_rows or not test_rows:
        raise ValueError("Dataset must contain train and test splits.")

    model = build_pipeline(args.max_features)
    model.fit([row[args.text_column] for row in train_rows], [row[args.label_column] for row in train_rows])

    x_test = [row[args.text_column] for row in test_rows]
    y_test = [row[args.label_column] for row in test_rows]
    y_pred = model.predict(x_test)
    labels = sorted(model.classes_)
    probabilities = model.predict_proba(x_test)

    prediction_rows: list[dict] = []
    for row, pred, proba in zip(test_rows, y_pred, probabilities, strict=True):
        prob_map = {label: round(float(score), 6) for label, score in zip(labels, proba, strict=True)}
        prediction_rows.append(
            {
                "id": row["id"],
                "source_platform": row["source_platform"],
                "source_dataset": row["source_dataset"],
                "source_split": row["source_split"],
                "text": row["text"],
                "true_label": row[args.label_column],
                "pred_label": pred,
                "pred_score": max(prob_map.values()),
                "probabilities": json.dumps(prob_map, ensure_ascii=False),
            }
        )

    report_dir = Path(args.report_dir)
    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    model_path = model_dir / "model.joblib"
    predictions_path = report_dir / "test_predictions.csv"
    metrics_path = report_dir / "metrics.json"
    report_path = report_dir / "report.md"

    joblib.dump(model, model_path)
    write_predictions(predictions_path, prediction_rows)

    metrics = {
        "accuracy": accuracy_score(y_test, y_pred),
        "macro_f1": f1_score(y_test, y_pred, average="macro"),
        "weighted_f1": f1_score(y_test, y_pred, average="weighted"),
        "train_size": len(train_rows),
        "test_size": len(test_rows),
        "train_label_counts": dict(Counter(row[args.label_column] for row in train_rows)),
        "test_label_counts": dict(Counter(y_test)),
        "labels": labels,
        "classification_report": classification_report(y_test, y_pred, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=labels).tolist(),
    }
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    prediction_summary = summarize_predictions(prediction_rows)
    write_markdown_report(report_path, metrics, prediction_summary, predictions_path, model_path)

    print(f"Model: {model_path}")
    print(f"Metrics: {metrics_path}")
    print(f"Predictions: {predictions_path}")
    print(f"Report: {report_path}")
    print(f"macro_f1={metrics['macro_f1']:.4f} accuracy={metrics['accuracy']:.4f}")


if __name__ == "__main__":
    main()
