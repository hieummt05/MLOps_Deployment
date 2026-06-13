#!/usr/bin/env python3
"""Build a focused audit sample from the Claude-reviewed queue."""

from __future__ import annotations

import argparse
import csv
import random
from collections import Counter, defaultdict
from pathlib import Path


CATEGORY_ORDER = (
    "service_complaint_to_other",
    "bug_report_feature_request_swap",
    "positive_to_negative",
)


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def category_matches(original: dict, reviewed: dict) -> list[str]:
    categories: list[str] = []
    old_need = original.get("user_need", "").strip()
    new_need = reviewed.get("manual_user_need", "").strip()
    old_sent = original.get("sentiment", "").strip()
    new_sent = reviewed.get("manual_sentiment", "").strip()

    if old_need == "service_complaint" and new_need == "other":
        categories.append("service_complaint_to_other")
    if {old_need, new_need} == {"bug_report", "feature_request"}:
        categories.append("bug_report_feature_request_swap")
    if old_sent == "positive" and new_sent == "negative":
        categories.append("positive_to_negative")
    return categories


def build_audit_rows(
    original_rows: list[dict],
    reviewed_rows: list[dict],
    *,
    per_category_cap: int,
    seed: int,
) -> tuple[list[dict], dict[str, int]]:
    original_by_id = {row["id"]: row for row in original_rows}
    category_buckets: dict[str, list[dict]] = defaultdict(list)

    for reviewed in reviewed_rows:
        original = original_by_id.get(reviewed.get("id", ""))
        if not original:
            continue

        categories = category_matches(original, reviewed)
        if not categories:
            continue

        audit_row = {
            **reviewed,
            "original_sentiment": original.get("sentiment", ""),
            "original_user_need": original.get("user_need", ""),
            "reviewed_sentiment": reviewed.get("manual_sentiment", ""),
            "reviewed_user_need": reviewed.get("manual_user_need", ""),
            "reviewed_decision": reviewed.get("review_decision", ""),
            "reviewed_note": reviewed.get("reviewer_note", ""),
            "audit_categories": ";".join(categories),
            "audit_final_sentiment": "",
            "audit_final_user_need": "",
            "audit_final_decision": "",
            "audit_note": "",
        }
        for category in categories:
            category_buckets[category].append(audit_row)

    rng = random.Random(seed)
    selected_by_id: dict[str, dict] = {}
    counts: dict[str, int] = {}

    for category in CATEGORY_ORDER:
        bucket = category_buckets.get(category, [])
        rng.shuffle(bucket)
        picked = bucket[:per_category_cap] if per_category_cap > 0 else bucket
        counts[category] = len(picked)
        for row in picked:
            row_id = row["id"]
            if row_id in selected_by_id:
                existing = selected_by_id[row_id]
                merged = set(filter(None, existing["audit_categories"].split(";")))
                merged.update(filter(None, row["audit_categories"].split(";")))
                existing["audit_categories"] = ";".join(
                    category_name for category_name in CATEGORY_ORDER if category_name in merged
                )
                continue
            selected_by_id[row_id] = dict(row)

    selected_rows = sorted(selected_by_id.values(), key=lambda row: int(row["id"]))
    return selected_rows, counts


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else [
        "id",
        "review_id",
        "cleaned_text",
        "original_sentiment",
        "original_user_need",
        "reviewed_sentiment",
        "reviewed_user_need",
        "reviewed_decision",
        "reviewed_note",
        "audit_categories",
        "audit_final_sentiment",
        "audit_final_user_need",
        "audit_final_decision",
        "audit_note",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_report(path: Path, rows: list[dict], counts: dict[str, int], args: argparse.Namespace) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    actual_counts = Counter()
    for row in rows:
        for category in filter(None, row.get("audit_categories", "").split(";")):
            actual_counts[category] += 1

    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Audit sample cho review tay\n\n")
        handle.write(f"- Queue goc: `{args.original_input}`\n")
        handle.write(f"- Queue Claude reviewed: `{args.reviewed_input}`\n")
        handle.write(f"- So dong trong file audit: `{len(rows)}`\n")
        handle.write(f"- Gioi han moi nhom: `{args.per_category_cap}`\n")
        handle.write(f"- Seed: `{args.seed}`\n\n")

        handle.write("## Phan bo theo nhom\n\n")
        handle.write("| Nhom | So dong duoc chon |\n")
        handle.write("|---|---:|\n")
        for category in CATEGORY_ORDER:
            handle.write(f"| `{category}` | {actual_counts.get(category, 0)} |\n")

        handle.write("\n## Cach review nhanh\n\n")
        handle.write("1. Xem cot `audit_categories` de biet vi sao dong nay duoc dua vao audit.\n")
        handle.write("2. So sanh `original_*` voi `reviewed_*`.\n")
        handle.write("3. Dien ket qua cuoi cung vao `audit_final_*` va `audit_note`.\n")
        handle.write("4. Neu muon chap nhan nhan cua Claude, co the copy `reviewed_*` sang `audit_final_*`.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--original-input",
        default="annotations/google_play_reviews_corpus_review_queue.csv",
        help="Original queue CSV.",
    )
    parser.add_argument(
        "--reviewed-input",
        default="annotations/google_play_reviews_corpus_review_queue_claude_reviewed.csv",
        help="Claude-reviewed queue CSV.",
    )
    parser.add_argument(
        "--output",
        default="annotations/google_play_reviews_corpus_review_audit_sample.csv",
        help="Audit sample CSV output.",
    )
    parser.add_argument(
        "--report",
        default="reports/google_play_reviews_corpus_review_audit_sample.md",
        help="Markdown report output.",
    )
    parser.add_argument(
        "--per-category-cap",
        type=int,
        default=100,
        help="Maximum rows to keep per audit category. Use 0 to keep all.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for sampling.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    original_rows = read_rows(Path(args.original_input))
    reviewed_rows = read_rows(Path(args.reviewed_input))
    audit_rows, counts = build_audit_rows(
        original_rows,
        reviewed_rows,
        per_category_cap=args.per_category_cap,
        seed=args.seed,
    )
    write_csv(Path(args.output), audit_rows)
    write_report(Path(args.report), audit_rows, counts, args)

    print(f"Audit sample rows: {len(audit_rows)}")
    print(f"Audit CSV: {args.output}")
    print(f"Audit report: {args.report}")
    for category in CATEGORY_ORDER:
        print(f"{category}: {counts.get(category, 0)}")


if __name__ == "__main__":
    main()
