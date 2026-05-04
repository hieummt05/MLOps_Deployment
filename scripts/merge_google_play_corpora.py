#!/usr/bin/env python3
"""Merge multiple Google Play corpus CSVs and deduplicate rows."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


RAW_FIELDNAMES = [
    "id",
    "source",
    "app_name",
    "app_id",
    "review_id",
    "review_date",
    "score",
    "thumbs_up_count",
    "sort",
    "lang",
    "country",
    "raw_text",
    "cleaned_text",
]
ANNOTATION_FIELDNAMES = RAW_FIELDNAMES + ["sentiment", "user_need", "note"]


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def dedupe_key(row: dict) -> tuple[str, str]:
    app_id = (row.get("app_id") or "").strip()
    review_id = (row.get("review_id") or "").strip()
    if review_id:
        return app_id, review_id
    return app_id, (row.get("cleaned_text") or "").strip().casefold()


def merge_rows(paths: list[Path]) -> tuple[list[dict], Counter]:
    merged: list[dict] = []
    seen: set[tuple[str, str]] = set()
    stats = Counter()

    for path in paths:
        rows = read_rows(path)
        stats[f"input_rows::{path.name}"] = len(rows)
        for row in rows:
            key = dedupe_key(row)
            if key in seen:
                stats["duplicate_rows"] += 1
                continue
            seen.add(key)
            merged.append(dict(row))
            stats["kept_rows"] += 1

    return merged, stats


def write_raw(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RAW_FIELDNAMES)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            writer.writerow({field: row.get(field, "") for field in RAW_FIELDNAMES if field != "id"} | {"id": idx})


def write_annotation(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ANNOTATION_FIELDNAMES)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            payload = {field: row.get(field, "") for field in ANNOTATION_FIELDNAMES if field != "id"}
            payload["sentiment"] = ""
            payload["user_need"] = ""
            payload["note"] = ""
            writer.writerow({"id": idx, **payload})


def write_report(path: Path, rows: list[dict], stats: Counter, inputs: list[str]) -> None:
    app_counts = Counter(row.get("app_name", "") for row in rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Bao cao merge corpus Google Play\n\n")
        handle.write("- Input files:\n")
        for item in inputs:
            handle.write(f"  - `{item}`\n")
        handle.write(f"- Tong so dong sau merge: `{len(rows)}`\n")
        handle.write(f"- So dong bi trung: `{stats.get('duplicate_rows', 0)}`\n\n")

        handle.write("## Phan bo theo app\n\n")
        handle.write("| App | So dong |\n")
        handle.write("|---|---:|\n")
        for app_name, count in sorted(app_counts.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"| `{app_name}` | {count} |\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        action="append",
        required=True,
        help="Input annotation-style CSV. Repeat for multiple files.",
    )
    parser.add_argument(
        "--raw-output",
        default="data/raw/google_play_reviews_corpus_merged.csv",
        help="Merged raw CSV output path.",
    )
    parser.add_argument(
        "--annotation-output",
        default="annotations/google_play_reviews_corpus_merged.csv",
        help="Merged annotation-ready CSV output path.",
    )
    parser.add_argument(
        "--report",
        default="reports/google_play_corpus_merged_summary.md",
        help="Markdown merge report output.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_paths = [Path(item) for item in args.input]
    merged_rows, stats = merge_rows(input_paths)
    write_raw(Path(args.raw_output), merged_rows)
    write_annotation(Path(args.annotation_output), merged_rows)
    write_report(Path(args.report), merged_rows, stats, args.input)

    print(f"Input files: {len(input_paths)}")
    print(f"Merged rows: {len(merged_rows)}")
    print(f"Duplicates removed: {stats.get('duplicate_rows', 0)}")
    print(f"Raw output: {args.raw_output}")
    print(f"Annotation output: {args.annotation_output}")
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
