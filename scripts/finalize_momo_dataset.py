#!/usr/bin/env python3
"""Merge manual review overrides into the auto-labeled MoMo dataset."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path


def read_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def normalize_decision(value: str) -> str:
    return value.strip().lower()


def manual_map(queue_rows: list[dict]) -> dict[str, dict]:
    result: dict[str, dict] = {}
    for row in queue_rows:
        key = row.get("review_id") or row.get("id", "")
        result[key] = row
    return result


def merge_rows(auto_rows: list[dict], review_rows: list[dict]) -> tuple[list[dict], dict]:
    review_lookup = manual_map(review_rows)
    merged_rows: list[dict] = []

    stats = Counter()
    for row in auto_rows:
        key = row.get("review_id") or row.get("id", "")
        review_row = review_lookup.get(key)
        merged = dict(row)

        merged["final_sentiment"] = row.get("sentiment", "")
        merged["final_user_need"] = row.get("user_need", "")
        merged["final_decision"] = "auto_keep"
        merged["reviewer_note"] = ""

        if review_row:
            decision = normalize_decision(review_row.get("review_decision", ""))
            manual_sentiment = review_row.get("manual_sentiment", "").strip()
            manual_user_need = review_row.get("manual_user_need", "").strip()
            reviewer_note = review_row.get("reviewer_note", "").strip()

            if manual_sentiment:
                merged["final_sentiment"] = manual_sentiment
                stats["sentiment_overrides"] += 1
            if manual_user_need:
                merged["final_user_need"] = manual_user_need
                stats["user_need_overrides"] += 1

            merged["reviewer_note"] = reviewer_note

            if decision == "drop":
                merged["final_decision"] = "drop"
                stats["dropped_rows"] += 1
            elif decision == "keep":
                merged["final_decision"] = "manual_keep"
                stats["reviewed_rows"] += 1
            elif decision == "unsure":
                merged["final_decision"] = "unsure"
                stats["unsure_rows"] += 1
            else:
                merged["final_decision"] = "needs_review"
                stats["unresolved_review_rows"] += 1
        else:
            stats["auto_only_rows"] += 1

        merged_rows.append(merged)

    return merged_rows, stats


def write_candidate_dataset(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kept_rows = [row for row in rows if row["final_decision"] != "drop"]
    fieldnames = list(kept_rows[0].keys()) if kept_rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(kept_rows)


def write_gold_dataset(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    gold_rows = [
        row
        for row in rows
        if (
            row["final_decision"] == "manual_keep"
            or (
                row["final_decision"] == "auto_keep"
                and row["review_flags"] == ""
            )
        )
        and row["final_sentiment"]
        and row["final_user_need"]
    ]
    fieldnames = list(gold_rows[0].keys()) if gold_rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(gold_rows)


def write_report(path: Path, rows: list[dict], stats: dict) -> None:
    sentiment_counts = Counter(
        row["final_sentiment"] for row in rows if row["final_decision"] != "drop"
    )
    need_counts = Counter(
        row["final_user_need"] for row in rows if row["final_decision"] != "drop"
    )
    decision_counts = Counter(row["final_decision"] for row in rows)

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# Bao cao finalization MoMo\n\n")
        f.write(f"- Tong so dong dau vao: `{len(rows)}`\n")
        f.write(f"- So dong bi drop: `{decision_counts.get('drop', 0)}`\n")
        f.write(f"- So dong manual keep: `{decision_counts.get('manual_keep', 0)}`\n")
        f.write(f"- So dong auto keep: `{decision_counts.get('auto_keep', 0)}`\n")
        f.write(f"- So dong chua review xong: `{decision_counts.get('needs_review', 0)}`\n")
        f.write(f"- So dong danh dau unsure: `{decision_counts.get('unsure', 0)}`\n")
        f.write(f"- Sentiment override: `{stats.get('sentiment_overrides', 0)}`\n")
        f.write(f"- User-need override: `{stats.get('user_need_overrides', 0)}`\n\n")

        f.write("## Phan bo sentiment sau finalization\n\n")
        f.write("| Label | So luong |\n")
        f.write("|---|---:|\n")
        for label in ("positive", "negative", "neutral"):
            f.write(f"| `{label}` | {sentiment_counts.get(label, 0)} |\n")

        f.write("\n## Phan bo user_need sau finalization\n\n")
        f.write("| Label | So luong |\n")
        f.write("|---|---:|\n")
        for label in (
            "feature_request",
            "bug_report",
            "support_need",
            "service_complaint",
            "other",
        ):
            f.write(f"| `{label}` | {need_counts.get(label, 0)} |\n")

        f.write("\n## Cach doc ket qua\n\n")
        f.write("- `auto_keep`: dong khong nam trong review queue, hoac chua can can thiep tay.\n")
        f.write("- `manual_keep`: dong da duoc nguoi review xac nhan giu lai.\n")
        f.write("- `needs_review`: dong nam trong queue nhung chua duoc chot.\n")
        f.write("- `drop`: dong nen loai khoi bo du lieu cuoi.\n")
        f.write("- `unsure`: dong can thao luan them truoc khi dua vao train.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--auto-input",
        default="annotations/momo_pilot_autolabeled.csv",
        help="Auto-labeled CSV input.",
    )
    parser.add_argument(
        "--review-input",
        default="annotations/momo_manual_review_queue.csv",
        help="Manual review queue CSV input.",
    )
    parser.add_argument(
        "--candidate-output",
        default="data/processed/momo_dataset_candidate.csv",
        help="Merged dataset output path.",
    )
    parser.add_argument(
        "--gold-output",
        default="data/processed/momo_dataset_gold.csv",
        help="Strict gold dataset output path.",
    )
    parser.add_argument(
        "--report",
        default="reports/momo_finalization_report.md",
        help="Markdown finalization report output.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    auto_rows = read_rows(Path(args.auto_input))
    review_rows = read_rows(Path(args.review_input))

    merged_rows, stats = merge_rows(auto_rows, review_rows)
    write_candidate_dataset(Path(args.candidate_output), merged_rows)
    write_gold_dataset(Path(args.gold_output), merged_rows)
    write_report(Path(args.report), merged_rows, stats)

    print(f"Auto rows: {len(auto_rows)}")
    print(f"Review rows: {len(review_rows)}")
    print(f"Candidate dataset: {args.candidate_output}")
    print(f"Gold dataset: {args.gold_output}")
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
