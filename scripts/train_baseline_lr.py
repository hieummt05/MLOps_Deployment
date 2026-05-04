#!/usr/bin/env python3
"""Train TF-IDF + Logistic Regression baselines for MoMo sentiment and user-need tasks."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


TASKS = (
    ("sentiment", "final_sentiment"),
    ("user_need", "final_user_need"),
)


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def eligible_rows(rows: list[dict], text_column: str) -> list[dict]:
    return [
        row
        for row in rows
        if row.get(text_column, "").strip()
        and row.get("final_decision", "") != "drop"
    ]


def filter_rare_labels(rows: list[dict], label_column: str, min_count: int) -> tuple[list[dict], dict]:
    counts = Counter(row[label_column] for row in rows if row.get(label_column, "").strip())
    kept_labels = {label for label, count in counts.items() if count >= min_count}
    filtered = [row for row in rows if row.get(label_column, "") in kept_labels]
    removed = {label: count for label, count in counts.items() if label not in kept_labels}
    return filtered, removed


def compute_test_size(n_rows: int, n_classes: int, test_ratio: float) -> int:
    test_size = max(int(round(n_rows * test_ratio)), n_classes)
    if test_size >= n_rows:
        test_size = max(1, n_rows - 1)
    return test_size


def build_pipeline(max_features: int) -> Pipeline:
    return Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    max_features=max_features,
                    sublinear_tf=True,
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    max_iter=1000,
                    class_weight="balanced",
                    solver="lbfgs",
                ),
            ),
        ]
    )


def train_one_task(
    rows: list[dict],
    task_name: str,
    label_column: str,
    text_column: str,
    min_class_count: int,
    test_ratio: float,
    max_features: int,
    model_dir: Path,
    report_dir: Path,
) -> dict:
    task_rows, removed_labels = filter_rare_labels(rows, label_column, min_class_count)
    label_counts = Counter(row[label_column] for row in task_rows)

    result = {
        "task": task_name,
        "status": "skipped",
        "total_rows": len(rows),
        "used_rows": len(task_rows),
        "removed_labels": removed_labels,
        "label_counts": dict(label_counts),
    }

    if len(label_counts) < 2:
        result["reason"] = "Not enough classes to train."
        return result

    texts = [row[text_column] for row in task_rows]
    labels = [row[label_column] for row in task_rows]
    test_size = compute_test_size(len(task_rows), len(label_counts), test_ratio)

    x_train, x_test, y_train, y_test = train_test_split(
        texts,
        labels,
        test_size=test_size,
        random_state=42,
        stratify=labels,
    )

    pipeline = build_pipeline(max_features=max_features)
    pipeline.fit(x_train, y_train)
    y_pred = pipeline.predict(x_test)

    accuracy = accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average="macro")
    weighted_f1 = f1_score(y_test, y_pred, average="weighted")
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

    task_model_dir = model_dir / task_name
    task_model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, task_model_dir / "model.joblib")

    predictions_path = report_dir / f"{task_name}_predictions.csv"
    with predictions_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["split", "text", "true_label", "pred_label"],
        )
        writer.writeheader()
        for text, true_label, pred_label in zip(x_test, y_test, y_pred):
            writer.writerow(
                {
                    "split": "test",
                    "text": text,
                    "true_label": true_label,
                    "pred_label": pred_label,
                }
            )

    metrics_path = report_dir / f"{task_name}_metrics.json"
    metrics_path.write_text(
        json.dumps(
            {
                "task": task_name,
                "accuracy": accuracy,
                "macro_f1": macro_f1,
                "weighted_f1": weighted_f1,
                "test_size": len(y_test),
                "train_size": len(y_train),
                "removed_labels": removed_labels,
                "label_counts": dict(label_counts),
                "classification_report": report,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result.update(
        {
            "status": "trained",
            "accuracy": accuracy,
            "macro_f1": macro_f1,
            "weighted_f1": weighted_f1,
            "train_size": len(y_train),
            "test_size": len(y_test),
            "predictions_path": str(predictions_path),
            "metrics_path": str(metrics_path),
        }
    )
    return result


def write_markdown_report(path: Path, input_path: str, text_column: str, results: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# Baseline TF-IDF + Logistic Regression\n\n")
        f.write(f"- Input dataset: `{input_path}`\n")
        f.write(f"- Text column: `{text_column}`\n")
        f.write("- Model: `TfidfVectorizer(1,2) + LogisticRegression`\n")
        f.write("- Split: `train_test_split(stratified, random_state=42)`\n\n")

        for result in results:
            f.write(f"## Task: `{result['task']}`\n\n")
            f.write(f"- Status: `{result['status']}`\n")
            f.write(f"- Total rows: `{result['total_rows']}`\n")
            f.write(f"- Used rows: `{result['used_rows']}`\n")

            if result.get("removed_labels"):
                f.write(f"- Removed labels: `{result['removed_labels']}`\n")
            if result.get("label_counts"):
                f.write(f"- Label counts: `{result['label_counts']}`\n")

            if result["status"] == "trained":
                f.write(f"- Train size: `{result['train_size']}`\n")
                f.write(f"- Test size: `{result['test_size']}`\n")
                f.write(f"- Accuracy: `{result['accuracy']:.4f}`\n")
                f.write(f"- Macro-F1: `{result['macro_f1']:.4f}`\n")
                f.write(f"- Weighted-F1: `{result['weighted_f1']:.4f}`\n")
                f.write(f"- Metrics JSON: `{result['metrics_path']}`\n")
                f.write(f"- Predictions CSV: `{result['predictions_path']}`\n")
            else:
                f.write(f"- Reason: `{result.get('reason', 'No reason provided')}`\n")

            f.write("\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="data/processed/momo_dataset_gold.csv",
        help="Input CSV for training.",
    )
    parser.add_argument(
        "--text-column",
        default="cleaned_text",
        help="Text column used as model input.",
    )
    parser.add_argument(
        "--min-class-count",
        type=int,
        default=2,
        help="Minimum number of samples required per class.",
    )
    parser.add_argument(
        "--test-ratio",
        type=float,
        default=0.2,
        help="Test split ratio.",
    )
    parser.add_argument(
        "--max-features",
        type=int,
        default=5000,
        help="Maximum number of TF-IDF features.",
    )
    parser.add_argument(
        "--model-dir",
        default="models/baselines",
        help="Directory to save trained models.",
    )
    parser.add_argument(
        "--report-dir",
        default="reports/baselines",
        help="Directory to save reports and predictions.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    report_dir = Path(args.report_dir)
    model_dir = Path(args.model_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)

    rows = eligible_rows(read_rows(input_path), args.text_column)
    results: list[dict] = []
    for task_name, label_column in TASKS:
        results.append(
            train_one_task(
                rows=rows,
                task_name=task_name,
                label_column=label_column,
                text_column=args.text_column,
                min_class_count=args.min_class_count,
                test_ratio=args.test_ratio,
                max_features=args.max_features,
                model_dir=model_dir,
                report_dir=report_dir,
            )
        )

    report_path = report_dir / "tfidf_lr_report.md"
    write_markdown_report(report_path, str(input_path), args.text_column, results)

    print(f"Input rows used for training pool: {len(rows)}")
    print(f"Main report: {report_path}")
    for result in results:
        if result["status"] == "trained":
            print(
                f"[{result['task']}] accuracy={result['accuracy']:.4f} "
                f"macro_f1={result['macro_f1']:.4f}"
            )
        else:
            print(f"[{result['task']}] skipped: {result.get('reason', 'unknown')}")


if __name__ == "__main__":
    main()
