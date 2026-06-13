#!/usr/bin/env python3
"""Interactive CLI to review the unresolved MoMo manual-review queue."""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import textwrap
from pathlib import Path


SENTIMENT_OPTIONS = {
    "": "",
    "a": "",
    "p": "positive",
    "n": "negative",
    "neu": "neutral",
}

USER_NEED_OPTIONS = {
    "": "",
    "a": "",
    "fr": "feature_request",
    "br": "bug_report",
    "sn": "support_need",
    "sc": "service_complaint",
    "o": "other",
}

DECISION_OPTIONS = {
    "k": "keep",
    "d": "drop",
    "u": "unsure",
    "s": "skip",
    "q": "quit",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def unresolved_indices(rows: list[dict[str, str]]) -> list[int]:
    indices: list[int] = []
    for idx, row in enumerate(rows):
        decision = (row.get("review_decision") or "").strip().lower()
        if decision not in {"keep", "drop", "unsure"}:
            indices.append(idx)
    return indices


def shorten(text: str, width: int = 120) -> str:
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return ""
    return textwrap.shorten(cleaned, width=width, placeholder=" ...")


def wrap_block(text: str, width: int = 100) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return "(trong)"
    return textwrap.fill(cleaned, width=width)


def prompt_decision() -> str:
    while True:
        raw = input("Quyet dinh [k=keep, d=drop, u=unsure, s=skip, q=quit]: ").strip().lower()
        if raw in DECISION_OPTIONS:
            return DECISION_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap mot trong: k, d, u, s, q.")


def prompt_sentiment(auto_value: str) -> str:
    help_text = (
        "Sentiment override [Enter/a=giu nhan auto, p=positive, n=negative, neu=neutral]"
        f" (auto={auto_value or 'trong'}): "
    )
    while True:
        raw = input(help_text).strip().lower()
        if raw in SENTIMENT_OPTIONS:
            return SENTIMENT_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap: Enter, a, p, n, neu.")


def prompt_user_need(auto_value: str) -> str:
    help_text = (
        "User-need override [Enter/a=giu nhan auto, fr/br/sn/sc/o]"
        f" (auto={auto_value or 'trong'}): "
    )
    while True:
        raw = input(help_text).strip().lower()
        if raw in USER_NEED_OPTIONS:
            return USER_NEED_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap: Enter, a, fr, br, sn, sc, o.")


def display_row(row: dict[str, str], position: int, total: int) -> None:
    print("\n" + "=" * 100)
    print(f"Dong can review: {position}/{total}")
    print(
        f"id={row.get('id', '')} | review_id={row.get('review_id', '')} | "
        f"date={row.get('review_date', '')} | score={row.get('score', '')}"
    )
    print(
        f"flag={row.get('primary_flag', '')} | review_flags={row.get('review_flags', '')} | "
        f"priority={row.get('review_priority', '')}"
    )
    print(
        f"auto_sentiment={row.get('sentiment', '')} | auto_user_need={row.get('user_need', '')}"
    )
    if row.get("sentiment_rule") or row.get("user_need_rule"):
        print(
            "rule="
            f"sentiment:{shorten(row.get('sentiment_rule', ''), 50)} | "
            f"user_need:{shorten(row.get('user_need_rule', ''), 50)}"
        )
    if row.get("note"):
        print(f"note={shorten(row.get('note', ''), 90)}")
    print("-" * 100)
    print(wrap_block(row.get("raw_text", "")))
    print("-" * 100)


def review_row(row: dict[str, str], position: int, total: int) -> str:
    display_row(row, position, total)
    decision = prompt_decision()
    if decision in {"skip", "quit"}:
        return decision

    row["review_decision"] = decision
    if decision in {"keep", "unsure"}:
        row["manual_sentiment"] = prompt_sentiment(row.get("sentiment", ""))
        row["manual_user_need"] = prompt_user_need(row.get("user_need", ""))
    else:
        row["manual_sentiment"] = ""
        row["manual_user_need"] = ""

    current_note = row.get("reviewer_note", "").strip()
    note = input(f"Reviewer note [Enter=giu nhu cu ({current_note or 'trong'})]: ").strip()
    row["reviewer_note"] = note if note else current_note
    return decision


def run_finalize(root: Path, queue_path: Path) -> int:
    finalize_script = root / "scripts" / "finalize_momo_dataset.py"
    cmd = [
        sys.executable,
        str(finalize_script),
        "--review-input",
        str(queue_path),
    ]
    print("\nDang chay finalize...")
    completed = subprocess.run(cmd, cwd=root, check=False)
    return completed.returncode


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--queue",
        default=str(root / "annotations" / "momo_manual_review_queue.csv"),
        help="Path to the manual-review queue CSV.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Review at most N unresolved rows in this session. 0 means all remaining rows.",
    )
    parser.add_argument(
        "--finalize",
        action="store_true",
        help="Run scripts/finalize_momo_dataset.py after the review session.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = project_root()
    queue_path = Path(args.queue).resolve()

    if not queue_path.exists():
        print(f"Khong tim thay file queue: {queue_path}", file=sys.stderr)
        return 1

    rows = read_rows(queue_path)
    if not rows:
        print("Queue dang rong, khong co gi de review.")
        return 0

    fieldnames = list(rows[0].keys())
    pending = unresolved_indices(rows)
    if not pending:
        print("Khong con dong nao chua review.")
        if args.finalize:
            return run_finalize(root, queue_path)
        return 0

    limit = len(pending) if args.limit <= 0 else min(args.limit, len(pending))
    session_indices = pending[:limit]
    reviewed = 0

    for position, row_index in enumerate(session_indices, start=1):
        result = review_row(rows[row_index], position, limit)
        if result == "quit":
            break
        if result == "skip":
            continue
        reviewed += 1
        write_rows(queue_path, rows, fieldnames)
        remaining = len(unresolved_indices(rows))
        print(f"Da luu. Con lai {remaining} dong chua review.")

    if reviewed == 0:
        print("Khong co thay doi nao duoc luu trong phien nay.")
    else:
        remaining = len(unresolved_indices(rows))
        print(f"\nDa luu {reviewed} dong. Con {remaining} dong chua review.")

    if args.finalize:
        return run_finalize(root, queue_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
