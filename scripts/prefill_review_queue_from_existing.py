#!/usr/bin/env python3
"""Prefill a new review queue using decisions from an existing reviewed queue."""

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


def row_key(row: dict) -> tuple[str, str]:
    app_id = (row.get("app_id") or "").strip()
    review_id = (row.get("review_id") or "").strip()
    if review_id:
        return app_id, review_id
    return app_id, (row.get("cleaned_text") or "").strip().casefold()


def prefill_rows(new_rows: list[dict], existing_rows: list[dict]) -> tuple[list[dict], Counter]:
    existing_map = {row_key(row): row for row in existing_rows}
    stats = Counter()

    for row in new_rows:
        matched = existing_map.get(row_key(row))
        if not matched:
            continue
        for field in ("manual_sentiment", "manual_user_need", "review_decision", "reviewer_note"):
            row[field] = matched.get(field, "")
        stats["prefilled_rows"] += 1
        stats[f"decision_{row.get('review_decision','') or 'blank'}"] += 1

    return new_rows, stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--new-queue",
        required=True,
        help="New queue CSV that needs to be prefilled.",
    )
    parser.add_argument(
        "--existing-reviewed-queue",
        required=True,
        help="Existing reviewed queue CSV with manual decisions.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output path for the prefilled queue.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    new_rows = read_rows(Path(args.new_queue))
    existing_rows = read_rows(Path(args.existing_reviewed_queue))
    prefilled_rows, stats = prefill_rows(new_rows, existing_rows)
    fieldnames = list(prefilled_rows[0].keys()) if prefilled_rows else []
    write_rows(Path(args.output), prefilled_rows, fieldnames)

    print(f"New queue rows: {len(new_rows)}")
    print(f"Existing reviewed rows: {len(existing_rows)}")
    print(f"Prefilled rows: {stats.get('prefilled_rows', 0)}")
    print(f"Output: {args.output}")
    for key in sorted(stats):
        if key == "prefilled_rows":
            continue
        print(f"{key}: {stats[key]}")


if __name__ == "__main__":
    main()
