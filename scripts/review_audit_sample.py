#!/usr/bin/env python3
"""Interactive CLI to review the focused Claude audit sample."""

from __future__ import annotations

import argparse
import csv
import sys
import textwrap
from pathlib import Path


SENTIMENT_OPTIONS = {
    "p": "positive",
    "n": "negative",
    "neu": "neutral",
}

USER_NEED_OPTIONS = {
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
}

ACTION_HELP = (
    "Hanh dong [c=chap nhan Claude, o=giu nhan goc, e=chinh tay, "
    "d=drop, s=skip, q=quit]: "
)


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


def pending_indices(rows: list[dict[str, str]]) -> list[int]:
    return [idx for idx, row in enumerate(rows) if not row.get("audit_final_decision", "").strip()]


def wrap_block(text: str, width: int = 100) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return "(trong)"
    return textwrap.fill(cleaned, width=width)


def prompt_action() -> str:
    while True:
        raw = input(ACTION_HELP).strip().lower()
        if raw in {"c", "o", "e", "d", "s", "q"}:
            return raw
        print("Gia tri khong hop le. Hay nhap: c, o, e, d, s, q.")


def prompt_sentiment(default: str) -> str:
    while True:
        raw = input(
            "Sentiment [p=positive, n=negative, neu=neutral]"
            f" (mac dinh={default or 'trong'}): "
        ).strip().lower()
        if raw == "" and default:
            return default
        if raw in SENTIMENT_OPTIONS:
            return SENTIMENT_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap: p, n, neu.")


def prompt_user_need(default: str) -> str:
    while True:
        raw = input(
            "User need [fr/br/sn/sc/o]"
            f" (mac dinh={default or 'trong'}): "
        ).strip().lower()
        if raw == "" and default:
            return default
        if raw in USER_NEED_OPTIONS:
            return USER_NEED_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap: fr, br, sn, sc, o.")


def prompt_decision(default: str) -> str:
    while True:
        raw = input(
            "Quyet dinh [k=keep, d=drop, u=unsure]"
            f" (mac dinh={default or 'trong'}): "
        ).strip().lower()
        if raw == "" and default:
            return default
        if raw in DECISION_OPTIONS:
            return DECISION_OPTIONS[raw]
        print("Gia tri khong hop le. Hay nhap: k, d, u.")


def display_row(row: dict[str, str], position: int, total: int) -> None:
    print("\n" + "=" * 110)
    print(
        f"Audit row {position}/{total} | id={row.get('id','')} | "
        f"review_id={row.get('review_id','')} | score={row.get('score','')}"
    )
    print(
        f"app={row.get('app_name','')} | categories={row.get('audit_categories','')} | "
        f"flag={row.get('primary_flag','')}"
    )
    print("-" * 110)
    print("ORIGINAL:")
    print(
        f"  sentiment={row.get('original_sentiment','')} | "
        f"user_need={row.get('original_user_need','')}"
    )
    print("CLAUDE:")
    print(
        f"  sentiment={row.get('reviewed_sentiment','')} | "
        f"user_need={row.get('reviewed_user_need','')} | "
        f"decision={row.get('reviewed_decision','')}"
    )
    if row.get("reviewed_note"):
        print(f"  note={row.get('reviewed_note','')}")
    print("-" * 110)
    print(wrap_block(row.get("cleaned_text", "") or row.get("raw_text", "")))
    print("-" * 110)


def apply_accept_claude(row: dict[str, str]) -> None:
    row["audit_final_sentiment"] = row.get("reviewed_sentiment", "")
    row["audit_final_user_need"] = row.get("reviewed_user_need", "")
    row["audit_final_decision"] = row.get("reviewed_decision", "") or "keep"
    row["audit_note"] = "accept_claude"


def apply_accept_original(row: dict[str, str]) -> None:
    row["audit_final_sentiment"] = row.get("original_sentiment", "")
    row["audit_final_user_need"] = row.get("original_user_need", "")
    row["audit_final_decision"] = "keep"
    row["audit_note"] = "accept_original"


def apply_drop(row: dict[str, str]) -> None:
    row["audit_final_sentiment"] = ""
    row["audit_final_user_need"] = ""
    row["audit_final_decision"] = "drop"
    note = input("Ly do drop [mac dinh=manual_drop]: ").strip()
    row["audit_note"] = note or "manual_drop"


def apply_manual_edit(row: dict[str, str]) -> None:
    default_sentiment = row.get("reviewed_sentiment", "") or row.get("original_sentiment", "")
    default_need = row.get("reviewed_user_need", "") or row.get("original_user_need", "")
    default_decision = row.get("reviewed_decision", "") or "keep"
    row["audit_final_sentiment"] = prompt_sentiment(default_sentiment)
    row["audit_final_user_need"] = prompt_user_need(default_need)
    row["audit_final_decision"] = prompt_decision(default_decision)
    note = input("Ghi chu [Enter=manual_edit]: ").strip()
    row["audit_note"] = note or "manual_edit"


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(root / "annotations" / "google_play_reviews_corpus_review_audit_sample.csv"),
        help="Path to the audit sample CSV.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Review at most N pending rows in this session. 0 means all remaining.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).resolve()

    if not input_path.exists():
        print(f"Khong tim thay file audit sample: {input_path}", file=sys.stderr)
        return 1

    rows = read_rows(input_path)
    if not rows:
        print("File audit sample dang rong.")
        return 0

    fieldnames = list(rows[0].keys())
    pending = pending_indices(rows)
    if not pending:
        print("Khong con dong nao chua review trong file audit.")
        return 0

    limit = len(pending) if args.limit <= 0 else min(args.limit, len(pending))
    session_indices = pending[:limit]
    reviewed = 0

    for position, row_index in enumerate(session_indices, start=1):
        row = rows[row_index]
        display_row(row, position, limit)
        action = prompt_action()

        if action == "q":
            break
        if action == "s":
            continue
        if action == "c":
            apply_accept_claude(row)
        elif action == "o":
            apply_accept_original(row)
        elif action == "d":
            apply_drop(row)
        elif action == "e":
            apply_manual_edit(row)

        write_rows(input_path, rows, fieldnames)
        reviewed += 1
        remaining = len(pending_indices(rows))
        print(f"Da luu. Con {remaining} dong chua review trong file audit.")

    if reviewed == 0:
        print("Khong co thay doi nao duoc luu trong phien nay.")
    else:
        remaining = len(pending_indices(rows))
        print(f"\nDa review {reviewed} dong. Con {remaining} dong chua review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
