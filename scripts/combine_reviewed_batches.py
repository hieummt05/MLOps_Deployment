#!/usr/bin/env python3
"""Combine all reviewed batch CSVs and write a progress report."""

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


def batch_name(path: Path) -> str:
    return path.stem


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--batch-dir",
        default="annotations/claude_review_batches_16k",
        help="Directory containing original batch CSV files.",
    )
    parser.add_argument(
        "--reviewed-dir",
        default="annotations/claude_review_batches_16k_reviewed",
        help="Directory containing reviewed batch CSV files.",
    )
    parser.add_argument(
        "--combined-output",
        default="annotations/claude_review_batches_16k_reviewed_all.csv",
        help="Combined reviewed CSV output path.",
    )
    parser.add_argument(
        "--report",
        default="reports/claude_review_batches_16k_reviewed_progress.md",
        help="Markdown progress report output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    batch_dir = Path(args.batch_dir)
    reviewed_dir = Path(args.reviewed_dir)

    batch_files = sorted(batch_dir.glob("batch_*.csv"))
    reviewed_files = sorted(reviewed_dir.glob("batch_*.csv"))
    reviewed_names = {batch_name(path) for path in reviewed_files}

    combined_rows: list[dict] = []
    progress_rows: list[dict] = []
    stats = Counter()

    for batch_path in batch_files:
        name = batch_name(batch_path)
        original_rows = read_rows(batch_path)
        status = "reviewed" if name in reviewed_names else "pending"
        reviewed_path = reviewed_dir / batch_path.name
        reviewed_rows = read_rows(reviewed_path) if reviewed_path.exists() else []

        decision_counts = Counter(row.get("review_decision", "") for row in reviewed_rows)
        if reviewed_rows:
            combined_rows.extend(reviewed_rows)
            stats["reviewed_rows"] += len(reviewed_rows)
        else:
            stats["pending_rows"] += len(original_rows)

        progress_rows.append(
            {
                "batch": name,
                "status": status,
                "rows": len(original_rows),
                "keep": decision_counts.get("keep", 0),
                "drop": decision_counts.get("drop", 0),
                "unsure": decision_counts.get("unsure", 0),
                "file": str(reviewed_path if reviewed_path.exists() else batch_path),
            }
        )

    combined_rows.sort(key=lambda row: int(row.get("id") or 0))
    fieldnames = list(combined_rows[0].keys()) if combined_rows else []
    if fieldnames:
        write_rows(Path(args.combined_output), combined_rows, fieldnames)

    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    with Path(args.report).open("w", encoding="utf-8") as handle:
        handle.write("# Tien do review batch Claude\n\n")
        handle.write(f"- Tong so batch: `{len(batch_files)}`\n")
        handle.write(f"- Batch da review: `{sum(1 for row in progress_rows if row['status'] == 'reviewed')}`\n")
        handle.write(f"- Batch chua review: `{sum(1 for row in progress_rows if row['status'] == 'pending')}`\n")
        handle.write(f"- Tong so dong da review: `{stats.get('reviewed_rows', 0)}`\n")
        handle.write(f"- Tong so dong chua review: `{stats.get('pending_rows', 0)}`\n\n")

        handle.write("| Batch | Status | Rows | Keep | Drop | Unsure | File |\n")
        handle.write("|---|---|---:|---:|---:|---:|---|\n")
        for row in progress_rows:
            handle.write(
                f"| `{row['batch']}` | `{row['status']}` | {row['rows']} | "
                f"{row['keep']} | {row['drop']} | {row['unsure']} | `{row['file']}` |\n"
            )

        handle.write("\n## Goi y tiep theo\n\n")
        pending_batches = [row["batch"] for row in progress_rows if row["status"] == "pending"]
        if pending_batches:
            for item in pending_batches[:5]:
                handle.write(f"- review tiep `{item}`\n")
        else:
            handle.write("- Tat ca batch da duoc review.\n")

    print(f"Total batches: {len(batch_files)}")
    print(f"Reviewed batches: {sum(1 for row in progress_rows if row['status'] == 'reviewed')}")
    print(f"Pending batches: {sum(1 for row in progress_rows if row['status'] == 'pending')}")
    print(f"Reviewed rows: {stats.get('reviewed_rows', 0)}")
    print(f"Pending rows: {stats.get('pending_rows', 0)}")
    if fieldnames:
        print(f"Combined reviewed CSV: {args.combined_output}")
    print(f"Progress report: {args.report}")


if __name__ == "__main__":
    main()
