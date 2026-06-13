#!/usr/bin/env python3
"""Split unresolved review-queue rows into Claude-friendly batch CSV files."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


BATCH_FIELDS = [
    "id",
    "app_name",
    "app_id",
    "review_id",
    "review_date",
    "score",
    "primary_flag",
    "review_flags",
    "sentiment",
    "user_need",
    "cleaned_text",
    "manual_sentiment",
    "manual_user_need",
    "review_decision",
    "reviewer_note",
]


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def filter_needs_review(rows: list[dict]) -> list[dict]:
    filtered = [row for row in rows if not (row.get("review_decision") or "").strip()]
    filtered.sort(
        key=lambda row: (
            int(row.get("review_priority") or 999),
            row.get("primary_flag", ""),
            int(row.get("id") or 0),
        )
    )
    return filtered


def write_batch(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=BATCH_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in BATCH_FIELDS})


def write_manifest(path: Path, batch_info: list[dict], total_rows: int, batch_size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Manifest Claude review batches\n\n")
        handle.write(f"- Tong so dong can review: `{total_rows}`\n")
        handle.write(f"- Batch size: `{batch_size}`\n")
        handle.write(f"- Tong so batch: `{len(batch_info)}`\n\n")

        handle.write("| Batch | So dong | App counts | Flag counts | File |\n")
        handle.write("|---|---:|---|---|---|\n")
        for item in batch_info:
            handle.write(
                f"| `{item['batch_name']}` | {item['row_count']} | {item['app_counts']} | "
                f"{item['flag_counts']} | `{item['file_path']}` |\n"
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv",
        help="Queue CSV that already contains prefilled review decisions.",
    )
    parser.add_argument(
        "--output-dir",
        default="annotations/claude_review_batches_16k",
        help="Directory for batch CSV files.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=200,
        help="Rows per batch.",
    )
    parser.add_argument(
        "--manifest",
        default="reports/claude_review_batches_16k_manifest.md",
        help="Markdown manifest output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_rows(Path(args.input))
    pending_rows = filter_needs_review(rows)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    batch_info: list[dict] = []
    for batch_index, start in enumerate(range(0, len(pending_rows), args.batch_size), start=1):
        batch_rows = pending_rows[start : start + args.batch_size]
        batch_name = f"batch_{batch_index:03d}"
        batch_path = output_dir / f"{batch_name}.csv"
        write_batch(batch_path, batch_rows)

        app_counts = Counter(row.get("app_name", "") for row in batch_rows)
        flag_counts = Counter(row.get("primary_flag", "") for row in batch_rows)
        batch_info.append(
            {
                "batch_name": batch_name,
                "row_count": len(batch_rows),
                "app_counts": ", ".join(f"{key}:{value}" for key, value in sorted(app_counts.items())),
                "flag_counts": ", ".join(f"{key}:{value}" for key, value in sorted(flag_counts.items())),
                "file_path": str(batch_path),
            }
        )

    write_manifest(Path(args.manifest), batch_info, len(pending_rows), args.batch_size)

    print(f"Pending rows split: {len(pending_rows)}")
    print(f"Batch size: {args.batch_size}")
    print(f"Batch count: {len(batch_info)}")
    print(f"Output dir: {args.output_dir}")
    print(f"Manifest: {args.manifest}")


if __name__ == "__main__":
    main()
