#!/usr/bin/env python3
"""Merge all reviewed Claude batch CSVs back into the 16k review queue."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def collect_reviewed_rows(reviewed_dir: Path) -> tuple[dict[str, dict], Counter]:
    stats = Counter()
    merged: dict[str, dict] = {}

    reviewed_files = sorted(reviewed_dir.glob("*.csv"))
    stats["reviewed_files"] = len(reviewed_files)

    for path in reviewed_files:
        rows = read_rows(path)
        stats["reviewed_rows"] += len(rows)
        for row in rows:
            row_id = row.get("id", "").strip()
            if not row_id:
                stats["missing_id_rows"] += 1
                continue
            decision = (row.get("review_decision") or "").strip()
            if decision not in {"keep", "drop", "unsure"}:
                stats["invalid_decision_rows"] += 1
                continue
            merged[row_id] = row
            stats[f"decision_{decision}"] += 1

    return merged, stats


def merge_into_queue(base_rows: list[dict], reviewed_map: dict[str, dict]) -> tuple[list[dict], Counter]:
    stats = Counter()

    for row in base_rows:
        row_id = row.get("id", "").strip()
        reviewed = reviewed_map.get(row_id)
        if not reviewed:
            continue

        row["manual_sentiment"] = reviewed.get("manual_sentiment", "").strip()
        row["manual_user_need"] = reviewed.get("manual_user_need", "").strip()
        row["review_decision"] = reviewed.get("review_decision", "").strip()
        row["reviewer_note"] = reviewed.get("reviewer_note", "").strip()
        stats["applied_rows"] += 1
        stats[f"applied_{row['review_decision']}"] += 1

    return base_rows, stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-queue",
        default="annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv",
        help="Base queue CSV to merge into.",
    )
    parser.add_argument(
        "--reviewed-dir",
        default="annotations/claude_review_batches_16k_reviewed",
        help="Directory containing reviewed batch CSV files.",
    )
    parser.add_argument(
        "--output",
        default="annotations/google_play_reviews_corpus_16k_review_queue_merged.csv",
        help="Merged queue output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    base_path = Path(args.base_queue)
    reviewed_dir = Path(args.reviewed_dir)

    if not base_path.exists():
        raise SystemExit(f"Base queue not found: {base_path}")
    if not reviewed_dir.exists():
        raise SystemExit(f"Reviewed dir not found: {reviewed_dir}")

    base_rows = read_rows(base_path)
    reviewed_map, reviewed_stats = collect_reviewed_rows(reviewed_dir)
    merged_rows, merge_stats = merge_into_queue(base_rows, reviewed_map)
    fieldnames = list(merged_rows[0].keys()) if merged_rows else []
    write_rows(Path(args.output), merged_rows, fieldnames)

    print(f"Base queue rows: {len(base_rows)}")
    print(f"Reviewed files: {reviewed_stats.get('reviewed_files', 0)}")
    print(f"Reviewed rows loaded: {reviewed_stats.get('reviewed_rows', 0)}")
    print(f"Rows applied: {merge_stats.get('applied_rows', 0)}")
    print(f"Output: {args.output}")
    for key in sorted(reviewed_stats):
        if key in {"reviewed_files", "reviewed_rows"}:
            continue
        print(f"{key}: {reviewed_stats[key]}")
    for key in sorted(merge_stats):
        if key == "applied_rows":
            continue
        print(f"{key}: {merge_stats[key]}")


if __name__ == "__main__":
    main()
