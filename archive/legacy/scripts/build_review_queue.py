#!/usr/bin/env python3
"""Build a manual-review queue from the auto-labeled MoMo dataset."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


FLAG_PRIORITY = {
    "possible_spam": 0,
    "mixed_signal": 1,
    "needs_manual_review": 2,
    "long_review": 3,
}


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def existing_manual_map(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows = read_rows(path)
    return {
        row.get("review_id") or row.get("id", ""): {
            "manual_sentiment": row.get("manual_sentiment", ""),
            "manual_user_need": row.get("manual_user_need", ""),
            "review_decision": row.get("review_decision", ""),
            "reviewer_note": row.get("reviewer_note", ""),
        }
        for row in rows
    }


def parse_flags(row: dict) -> list[str]:
    return [flag for flag in row.get("review_flags", "").split(";") if flag]


def priority_for(flags: list[str]) -> int:
    if not flags:
        return 999
    return min(FLAG_PRIORITY.get(flag, 999) for flag in flags)


def queue_rows(rows: list[dict], existing_manual: dict[str, dict]) -> list[dict]:
    queued: list[dict] = []
    for row in rows:
        flags = parse_flags(row)
        if not flags:
            continue
        manual_key = row.get("review_id") or row.get("id", "")
        manual_fields = existing_manual.get(
            manual_key,
            {
                "manual_sentiment": "",
                "manual_user_need": "",
                "review_decision": "",
                "reviewer_note": "",
            },
        )
        queued.append(
            {
                **row,
                "review_priority": priority_for(flags),
                "primary_flag": min(flags, key=lambda flag: FLAG_PRIORITY.get(flag, 999)),
                **manual_fields,
            }
        )

    queued.sort(
        key=lambda row: (
            int(row["review_priority"]),
            int(row.get("id", 0)),
        )
    )
    return queued


def write_queue(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(path: Path, queue: list[dict], total_rows: int) -> None:
    primary_counts = Counter(row["primary_flag"] for row in queue)
    all_flag_counts = Counter(
        flag
        for row in queue
        for flag in parse_flags(row)
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# Tom tat hang cho review thu cong\n\n")
        f.write(f"- Tong so dong trong bo du lieu: `{total_rows}`\n")
        f.write(f"- Tong so dong can review: `{len(queue)}`\n\n")

        f.write("## Uu tien review\n\n")
        f.write("1. `possible_spam`\n")
        f.write("2. `mixed_signal`\n")
        f.write("3. `needs_manual_review`\n")
        f.write("4. `long_review`\n\n")

        f.write("## Dem theo primary_flag\n\n")
        f.write("| Flag | So luong |\n")
        f.write("|---|---:|\n")
        for flag in ("possible_spam", "mixed_signal", "needs_manual_review", "long_review"):
            f.write(f"| `{flag}` | {primary_counts.get(flag, 0)} |\n")

        f.write("\n## Dem theo tong so flag\n\n")
        f.write("| Flag | So luong |\n")
        f.write("|---|---:|\n")
        for flag in ("possible_spam", "mixed_signal", "needs_manual_review", "long_review"):
            f.write(f"| `{flag}` | {all_flag_counts.get(flag, 0)} |\n")

        f.write("\n## Cach xu ly nhanh\n\n")
        f.write("- `possible_spam`: xem co nen loai khoi bo du lieu khong.\n")
        f.write("- `mixed_signal`: doc lai ca sentiment va user_need.\n")
        f.write("- `needs_manual_review`: thuong la review tieu cuc nhung chua ro user_need.\n")
        f.write("- `long_review`: doc ky de chon y chinh de gan nhan.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="annotations/momo_pilot_autolabeled.csv",
        help="Auto-labeled input CSV.",
    )
    parser.add_argument(
        "--output",
        default="annotations/momo_manual_review_queue.csv",
        help="Output CSV for manual review queue.",
    )
    parser.add_argument(
        "--summary",
        default="reports/momo_manual_review_queue.md",
        help="Markdown summary output.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = read_rows(Path(args.input))
    output_path = Path(args.output)
    queue = queue_rows(rows, existing_manual_map(output_path))
    write_queue(output_path, queue)
    write_summary(Path(args.summary), queue, len(rows))

    print(f"Input rows: {len(rows)}")
    print(f"Queued rows: {len(queue)}")
    print(f"Queue CSV: {args.output}")
    print(f"Queue summary: {args.summary}")


if __name__ == "__main__":
    main()
