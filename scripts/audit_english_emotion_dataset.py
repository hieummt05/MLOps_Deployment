#!/usr/bin/env python3
"""Audit an English emotion dataset before training or release.

The audit is intentionally lightweight and uses only the Python standard
library so it can run before the heavier data-quality stack is installed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean, median
from typing import Any


LABELS = {"anger", "disgust", "fear", "joy", "love", "neutral", "optimism", "sadness", "surprise"}
TEXT_COLUMNS = ("cleaned_text", "text", "comment", "review", "content")


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
    text = re.sub(r"@\w+", " USER ", text)
    text = re.sub(r"#", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def row_text(row: dict[str, str]) -> str:
    for column in TEXT_COLUMNS:
        if row.get(column, "").strip():
            return row[column].strip()
    return ""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def safe_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def percent(value: int, total: int) -> str:
    return f"{(value / (total or 1)):.2%}"


def audit(path: Path) -> dict[str, Any]:
    rows = read_rows(path)
    normalized = [normalize_text(row_text(row)) for row in rows]
    text_lengths = [len(text.split()) for text in normalized if text]
    duplicate_counter = Counter(normalized)
    duplicate_rows = sum(count - 1 for text, count in duplicate_counter.items() if text and count > 1)
    empty_text_rows = sum(1 for text in normalized if not text)
    short_text_rows = sum(1 for text in normalized if 0 < len(text.split()) < 4)
    labels = Counter(row.get("label_name", "") for row in rows)
    invalid_labels = sum(1 for row in rows if row.get("label_name", "") not in LABELS)
    tiers = Counter(row.get("label_tier", "unknown") or "unknown" for row in rows)
    splits = Counter(row.get("source_split", "unknown") or "unknown" for row in rows)
    sources = Counter(row.get("source_dataset", "unknown") or "unknown" for row in rows)
    platforms = Counter(row.get("source_platform", "unknown") or "unknown" for row in rows)
    confidence_values = [safe_float(row.get("confidence", "")) for row in rows if row.get("confidence", "")]
    low_confidence = sum(1 for value in confidence_values if value < 0.75)
    review_band = sum(1 for value in confidence_values if 0.45 <= value < 0.75)

    return {
        "dataset_path": str(path),
        "dataset_sha256": sha256_file(path) if path.exists() else "",
        "rows": len(rows),
        "columns": list(rows[0].keys()) if rows else [],
        "empty_text_rows": empty_text_rows,
        "short_text_rows_lt4_tokens": short_text_rows,
        "exact_duplicate_rows": duplicate_rows,
        "duplicate_rate": duplicate_rows / (len(rows) or 1),
        "invalid_label_rows": invalid_labels,
        "label_distribution": dict(sorted(labels.items())),
        "tier_distribution": dict(sorted(tiers.items())),
        "split_distribution": dict(sorted(splits.items())),
        "source_dataset_distribution": dict(sources.most_common()),
        "source_platform_distribution": dict(sorted(platforms.items())),
        "confidence": {
            "count": len(confidence_values),
            "min": min(confidence_values) if confidence_values else None,
            "max": max(confidence_values) if confidence_values else None,
            "mean": mean(confidence_values) if confidence_values else None,
            "median": median(confidence_values) if confidence_values else None,
            "low_confidence_lt_075": low_confidence,
            "review_band_045_to_075": review_band,
        },
        "text_length_tokens": {
            "count": len(text_lengths),
            "min": min(text_lengths) if text_lengths else None,
            "max": max(text_lengths) if text_lengths else None,
            "mean": mean(text_lengths) if text_lengths else None,
            "median": median(text_lengths) if text_lengths else None,
        },
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def write_markdown(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = int(payload["rows"])
    lines = [
        "# English Emotion Dataset Quality Audit",
        "",
        f"- Dataset: `{payload['dataset_path']}`",
        f"- Rows: `{rows}`",
        f"- SHA256: `{payload['dataset_sha256']}`",
        f"- Empty text rows: `{payload['empty_text_rows']}`",
        f"- Short text rows `<4 tokens`: `{payload['short_text_rows_lt4_tokens']}`",
        f"- Exact duplicate rows: `{payload['exact_duplicate_rows']}` ({payload['duplicate_rate']:.2%})",
        f"- Invalid label rows: `{payload['invalid_label_rows']}`",
        "",
        "## Label Distribution",
        "",
        "| Label | Rows | Percent |",
        "|---|---:|---:|",
    ]
    for label, count in payload["label_distribution"].items():
        lines.append(f"| `{label}` | {count} | {percent(count, rows)} |")

    for title, key in [
        ("Tier Distribution", "tier_distribution"),
        ("Split Distribution", "split_distribution"),
        ("Source Platform Distribution", "source_platform_distribution"),
    ]:
        lines.extend(["", f"## {title}", "", "| Name | Rows |", "|---|---:|"])
        for name, count in payload[key].items():
            lines.append(f"| `{name}` | {count} |")

    lines.extend(
        [
            "",
            "## Confidence",
            "",
            f"- Count: `{payload['confidence']['count']}`",
            f"- Mean: `{payload['confidence']['mean']}`",
            f"- Median: `{payload['confidence']['median']}`",
            f"- Low confidence `<0.75`: `{payload['confidence']['low_confidence_lt_075']}`",
            f"- Review band `0.45-0.75`: `{payload['confidence']['review_band_045_to_075']}`",
            "",
            "## Text Length",
            "",
            f"- Mean tokens: `{payload['text_length_tokens']['mean']}`",
            f"- Median tokens: `{payload['text_length_tokens']['median']}`",
            f"- Max tokens: `{payload['text_length_tokens']['max']}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--json-out", default="docs/reports/english_emotion_dataset_quality_report.json")
    parser.add_argument("--markdown-out", default="docs/reports/english_emotion_dataset_quality_report.md")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = audit(Path(args.dataset))
    write_json(Path(args.json_out), payload)
    write_markdown(Path(args.markdown_out), payload)
    print(f"Audit JSON: {args.json_out}")
    print(f"Audit report: {args.markdown_out}")


if __name__ == "__main__":
    main()
