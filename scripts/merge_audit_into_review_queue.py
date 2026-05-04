#!/usr/bin/env python3
"""Merge reviewed audit decisions back into the Claude-reviewed queue."""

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


def merge_rows(queue_rows: list[dict], audit_rows: list[dict]) -> tuple[list[dict], Counter]:
    audit_by_id = {row["id"]: row for row in audit_rows if row.get("audit_final_decision", "").strip()}
    stats = Counter()

    for row in queue_rows:
        audit = audit_by_id.get(row.get("id", ""))
        if not audit:
            continue

        row["manual_sentiment"] = audit.get("audit_final_sentiment", "").strip()
        row["manual_user_need"] = audit.get("audit_final_user_need", "").strip()
        row["review_decision"] = audit.get("audit_final_decision", "").strip()

        note_parts = []
        if audit.get("audit_note", "").strip():
            note_parts.append(audit["audit_note"].strip())
        if audit.get("audit_categories", "").strip():
            note_parts.append(f"audit={audit['audit_categories'].strip()}")
        if audit.get("reviewed_note", "").strip():
            note_parts.append(f"reviewed={audit['reviewed_note'].strip()}")
        row["reviewer_note"] = " | ".join(note_parts)

        stats["merged_rows"] += 1
        stats[f"decision_{row['review_decision']}"] += 1

    return queue_rows, stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--queue-input",
        default="annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv",
        help="Claude-reviewed queue CSV.",
    )
    parser.add_argument(
        "--audit-input",
        default="annotations/google_play_reviews_corpus_review_audit_sample.csv",
        help="Audit sample CSV with audit_final_* columns filled in.",
    )
    parser.add_argument(
        "--output",
        default="annotations/google_play_reviews_corpus_review_queue_v2.csv",
        help="Merged queue output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    queue_rows = read_rows(Path(args.queue_input))
    audit_rows = read_rows(Path(args.audit_input))
    merged_rows, stats = merge_rows(queue_rows, audit_rows)
    fieldnames = list(merged_rows[0].keys()) if merged_rows else []
    write_rows(Path(args.output), merged_rows, fieldnames)

    print(f"Queue rows: {len(queue_rows)}")
    print(f"Audit rows: {len(audit_rows)}")
    print(f"Merged rows: {stats.get('merged_rows', 0)}")
    print(f"Output: {args.output}")
    for key in sorted(stats):
        if key == "merged_rows":
            continue
        print(f"{key}: {stats[key]}")


if __name__ == "__main__":
    main()
