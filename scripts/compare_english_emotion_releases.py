#!/usr/bin/env python3
"""Compare English emotion V1 and V2 metrics/datasets."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


METRIC_KEYS = ("accuracy", "micro_f1", "macro_f1", "weighted_f1")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def dataset_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path), "exists": False}
    labels: Counter[str] = Counter()
    tiers: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    rows = 0
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows += 1
            labels[row.get("label_name", "")] += 1
            tiers[row.get("label_tier", "unknown")] += 1
            sources[row.get("source_dataset", "unknown")] += 1
    return {
        "path": str(path),
        "exists": True,
        "rows": rows,
        "labels": dict(sorted(labels.items())),
        "tiers": dict(sorted(tiers.items())),
        "top_sources": dict(sources.most_common(12)),
    }


def metric_delta(old: dict[str, Any], new: dict[str, Any]) -> dict[str, dict[str, float]]:
    result: dict[str, dict[str, float]] = {}
    for key in METRIC_KEYS:
        old_default = old.get("accuracy", 0.0) if key == "micro_f1" else 0.0
        new_default = new.get("accuracy", 0.0) if key == "micro_f1" else 0.0
        old_value = float(old.get(key, old_default) or old_default or 0.0)
        new_value = float(new.get(key, new_default) or new_default or 0.0)
        result[key] = {"old": old_value, "new": new_value, "delta": new_value - old_value}
    return result


def per_class_delta(old: dict[str, Any], new: dict[str, Any]) -> dict[str, dict[str, float]]:
    old_f1 = old.get("per_class_f1", {}) or {}
    new_f1 = new.get("per_class_f1", {}) or {}
    labels = sorted(set(old_f1) | set(new_f1))
    return {
        label: {
            "old": float(old_f1.get(label, 0.0) or 0.0),
            "new": float(new_f1.get(label, 0.0) or 0.0),
            "delta": float(new_f1.get(label, 0.0) or 0.0) - float(old_f1.get(label, 0.0) or 0.0),
        }
        for label in labels
    }


def gate_reasons(metrics: dict[str, Any], macro: float, accuracy: float, micro: float, min_class: float) -> list[str]:
    reasons: list[str] = []
    if float(metrics.get("macro_f1", 0.0) or 0.0) < macro:
        reasons.append(f"macro_f1 < {macro}")
    if float(metrics.get("accuracy", 0.0) or 0.0) < accuracy:
        reasons.append(f"accuracy < {accuracy}")
    if float(metrics.get("micro_f1", metrics.get("accuracy", 0.0)) or 0.0) < micro:
        reasons.append(f"micro_f1 < {micro}")
    low = {
        label: value
        for label, value in (metrics.get("per_class_f1", {}) or {}).items()
        if float(value) < min_class
    }
    if low:
        reasons.append(f"per-class F1 below {min_class}: {low}")
    return reasons


def write_markdown(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        "# English Emotion V1 vs V2 Comparison",
        "",
        f"- Old metrics: `{payload['old_metrics_path']}`",
        f"- New metrics: `{payload['new_metrics_path']}`",
        f"- Recommendation: `{payload['recommendation']}`",
        "",
        "## Main Metrics",
        "",
        "| Metric | Old | New | Delta |",
        "|---|---:|---:|---:|",
    ]
    for key, values in payload["metrics"].items():
        lines.append(f"| `{key}` | {values['old']:.4f} | {values['new']:.4f} | {values['delta']:+.4f} |")

    lines.extend(["", "## Per-class F1", "", "| Label | Old | New | Delta |", "|---|---:|---:|---:|"])
    for label, values in payload["per_class_f1"].items():
        lines.append(f"| `{label}` | {values['old']:.4f} | {values['new']:.4f} | {values['delta']:+.4f} |")

    for title, key in [("Old Dataset", "old_dataset"), ("New Dataset", "new_dataset")]:
        dataset = payload[key]
        lines.extend(["", f"## {title}", ""])
        if not dataset.get("exists"):
            lines.append(f"- Dataset not found: `{dataset['path']}`")
            continue
        lines.append(f"- Path: `{dataset['path']}`")
        lines.append(f"- Rows: `{dataset['rows']}`")
        lines.extend(["", "### Label Distribution", "", "| Label | Rows |", "|---|---:|"])
        for label, count in dataset["labels"].items():
            lines.append(f"| `{label}` | {count} |")

    lines.extend(["", "## Gate Reasons", ""])
    if payload["gate_reasons"]:
        for reason in payload["gate_reasons"]:
            lines.append(f"- {reason}")
    else:
        lines.append("- Candidate passes the default promotion gate.")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-metrics", default="docs/reports/english_emotion_roberta_metrics.json")
    parser.add_argument("--new-metrics", default="docs/reports/english_emotion_roberta_v2_150k_metrics.json")
    parser.add_argument("--old-dataset", default="data/processed/english_emotion_100k.csv")
    parser.add_argument("--new-dataset", default="data/processed/english_emotion_150k.csv")
    parser.add_argument("--json-out", default="docs/reports/english_emotion_v1_vs_v2_comparison.json")
    parser.add_argument("--markdown-out", default="docs/reports/english_emotion_v1_vs_v2_comparison.md")
    parser.add_argument("--macro-f1-threshold", type=float, default=0.65)
    parser.add_argument("--accuracy-threshold", type=float, default=0.80)
    parser.add_argument("--micro-f1-threshold", type=float, default=0.80)
    parser.add_argument("--min-class-f1-threshold", type=float, default=0.30)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    old_metrics = read_json(Path(args.old_metrics))
    new_metrics = read_json(Path(args.new_metrics))
    metrics = metric_delta(old_metrics, new_metrics)
    class_delta = per_class_delta(old_metrics, new_metrics)
    reasons = gate_reasons(
        new_metrics,
        args.macro_f1_threshold,
        args.accuracy_threshold,
        args.micro_f1_threshold,
        args.min_class_f1_threshold,
    )
    better = (
        metrics["macro_f1"]["delta"] >= 0
        and metrics["micro_f1"]["delta"] >= -0.02
        and metrics["accuracy"]["delta"] >= -0.02
    )
    recommendation = "promote_candidate" if better and not reasons else "archive_candidate_only"
    payload = {
        "old_metrics_path": args.old_metrics,
        "new_metrics_path": args.new_metrics,
        "metrics": metrics,
        "per_class_f1": class_delta,
        "old_dataset": dataset_summary(Path(args.old_dataset)),
        "new_dataset": dataset_summary(Path(args.new_dataset)),
        "gate_reasons": reasons,
        "recommendation": recommendation,
    }
    Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json_out).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_markdown(Path(args.markdown_out), payload)
    print(f"Comparison JSON: {args.json_out}")
    print(f"Comparison report: {args.markdown_out}")
    print(f"Recommendation: {recommendation}")


if __name__ == "__main__":
    main()
