#!/usr/bin/env python3
"""Predict emotions for every row in a CSV and write an aggregate report."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import joblib


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_predictions(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, rows: list[dict], predictions_path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    by_emotion = Counter(row["pred_label"] for row in rows)
    by_source = Counter(row.get("source_platform", "unknown") for row in rows)
    low_conf = [row for row in rows if float(row["pred_score"]) < 0.45]

    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Emotion Prediction Report\n\n")
        handle.write(f"- Input rows predicted: `{len(rows)}`\n")
        handle.write(f"- Predictions CSV: `{predictions_path}`\n")
        handle.write(f"- Low-confidence rows (`score < 0.45`): `{len(low_conf)}`\n\n")

        handle.write("## Predicted emotions\n\n")
        handle.write("| Emotion | Rows | Percent |\n|---|---:|---:|\n")
        total = len(rows) or 1
        for label, count in sorted(by_emotion.items()):
            handle.write(f"| `{label}` | {count} | {count / total:.2%} |\n")

        handle.write("\n## Source platforms\n\n")
        handle.write("| Source | Rows |\n|---|---:|\n")
        for source, count in sorted(by_source.items()):
            handle.write(f"| `{source}` | {count} |\n")

        handle.write("\n## Recommended review queue\n\n")
        handle.write("Review low-confidence rows first, then classes with low support or high business risk.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="model/artifacts/english_emotion_baseline/model.joblib")
    parser.add_argument("--input", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--text-column", default="cleaned_text")
    parser.add_argument("--output", default="docs/reports/english_emotion_predictions/predictions.csv")
    parser.add_argument("--report", default="docs/reports/english_emotion_predictions/report.md")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model = joblib.load(args.model)
    rows = [row for row in read_rows(Path(args.input)) if row.get(args.text_column, "").strip()]
    labels = list(model.classes_)
    probs = model.predict_proba([row[args.text_column] for row in rows])
    preds = model.predict([row[args.text_column] for row in rows])

    output_rows: list[dict] = []
    base_fields = list(rows[0].keys()) if rows else []
    for row, pred, proba in zip(rows, preds, probs, strict=True):
        prob_map = {label: round(float(score), 6) for label, score in zip(labels, proba, strict=True)}
        output = dict(row)
        output["pred_label"] = pred
        output["pred_score"] = max(prob_map.values())
        output["probabilities"] = json.dumps(prob_map, ensure_ascii=False)
        output_rows.append(output)

    extra_fields = ["pred_label", "pred_score", "probabilities"]
    output_path = Path(args.output)
    report_path = Path(args.report)
    write_predictions(output_path, output_rows, base_fields + [field for field in extra_fields if field not in base_fields])
    write_report(report_path, output_rows, output_path)

    print(f"Predictions: {output_path}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
