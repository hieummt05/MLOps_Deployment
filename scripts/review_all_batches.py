#!/usr/bin/env python3
"""Interactive CLI to review all pending batch CSV files in sequence."""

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
    "Hanh dong [a=chap nhan nhan hien tai, e=chinh tay, d=drop, s=skip, q=quit]: "
)


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def pending_indices(rows: list[dict[str, str]]) -> list[int]:
    return [idx for idx, row in enumerate(rows) if not (row.get("review_decision") or "").strip()]


def wrap_block(text: str, width: int = 100) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return "(trong)"
    return textwrap.fill(cleaned, width=width)


def prompt_action() -> str:
    while True:
        raw = input(ACTION_HELP).strip().lower()
        if raw in {"a", "e", "d", "s", "q"}:
            return raw
        print("Gia tri khong hop le. Hay nhap: a, e, d, s, q.")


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


def display_row(
    row: dict[str, str],
    batch_name: str,
    batch_position: int,
    batch_total: int,
    session_position: int,
    session_total: int,
) -> None:
    print("\n" + "=" * 110)
    print(
        f"Batch {batch_name} | dong {batch_position}/{batch_total} | "
        f"phien {session_position}/{session_total}"
    )
    print(
        f"id={row.get('id','')} | review_id={row.get('review_id','')} | "
        f"app={row.get('app_name','')} | score={row.get('score','')}"
    )
    print(
        f"flag={row.get('primary_flag','')} | review_flags={row.get('review_flags','')}"
    )
    print("-" * 110)
    print(
        f"AUTO: sentiment={row.get('sentiment','')} | "
        f"user_need={row.get('user_need','')}"
    )
    if row.get("manual_sentiment") or row.get("manual_user_need") or row.get("reviewer_note"):
        print(
            f"HIEN TAI: sentiment={row.get('manual_sentiment','')} | "
            f"user_need={row.get('manual_user_need','')} | "
            f"decision={row.get('review_decision','')} | note={row.get('reviewer_note','')}"
        )
    print("-" * 110)
    print(wrap_block(row.get("cleaned_text", "")))
    print("-" * 110)


def apply_accept_auto(row: dict[str, str]) -> None:
    row["manual_sentiment"] = row.get("sentiment", "")
    row["manual_user_need"] = row.get("user_need", "")
    row["review_decision"] = "keep"
    row["reviewer_note"] = "accept_auto"


def apply_drop(row: dict[str, str]) -> None:
    row["manual_sentiment"] = ""
    row["manual_user_need"] = ""
    row["review_decision"] = "drop"
    note = input("Ly do drop [mac dinh=manual_drop]: ").strip()
    row["reviewer_note"] = note or "manual_drop"


def apply_manual_edit(row: dict[str, str]) -> None:
    default_sentiment = row.get("manual_sentiment", "") or row.get("sentiment", "")
    default_need = row.get("manual_user_need", "") or row.get("user_need", "")
    default_decision = row.get("review_decision", "") or "keep"
    final_decision = prompt_decision(default_decision)

    if final_decision == "drop":
        row["manual_sentiment"] = ""
        row["manual_user_need"] = ""
    else:
        row["manual_sentiment"] = prompt_sentiment(default_sentiment)
        row["manual_user_need"] = prompt_user_need(default_need)

    row["review_decision"] = final_decision
    note = input("Ghi chu [Enter=manual_edit]: ").strip()
    row["reviewer_note"] = note or "manual_edit"


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir",
        default=str(root / "annotations" / "claude_review_batches_16k"),
        help="Directory containing source batch CSV files.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(root / "annotations" / "claude_review_batches_16k_reviewed"),
        help="Directory to store reviewed batch CSV files.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Review at most N pending rows in this session. 0 means all remaining rows.",
    )
    parser.add_argument(
        "--start-batch",
        default="",
        help="Optional batch stem to start from, for example batch_005.",
    )
    return parser.parse_args()


def reviewed_path(output_dir: Path, batch_path: Path) -> Path:
    return output_dir / batch_path.name


def load_batch_rows(batch_path: Path, output_dir: Path) -> tuple[list[dict[str, str]], list[str], Path]:
    target_path = reviewed_path(output_dir, batch_path)
    source_path = target_path if target_path.exists() else batch_path
    rows = read_rows(source_path)
    if not rows:
        return rows, [], target_path
    fieldnames = list(rows[0].keys())
    return rows, fieldnames, target_path


def main() -> int:
    args = parse_args()
    input_dir = Path(args.input_dir).resolve()
    output_dir = Path(args.output_dir).resolve()

    if not input_dir.exists():
        print(f"Khong tim thay thu muc batch: {input_dir}", file=sys.stderr)
        return 1

    batch_files = sorted(input_dir.glob("batch_*.csv"))
    if args.start_batch:
        batch_files = [path for path in batch_files if path.stem >= args.start_batch]

    if not batch_files:
        print("Khong tim thay batch nao de review.")
        return 0

    total_pending = 0
    batch_state: list[tuple[Path, list[dict[str, str]], list[str], Path, list[int]]] = []
    for batch_path in batch_files:
        rows, fieldnames, target_path = load_batch_rows(batch_path, output_dir)
        pending = pending_indices(rows)
        total_pending += len(pending)
        batch_state.append((batch_path, rows, fieldnames, target_path, pending))

    if total_pending == 0:
        print("Tat ca batch trong pham vi da duoc review xong.")
        return 0

    session_limit = total_pending if args.limit <= 0 else min(args.limit, total_pending)
    session_reviewed = 0

    for batch_path, rows, fieldnames, target_path, pending in batch_state:
        if session_reviewed >= session_limit:
            break
        if not pending:
            continue

        for local_position, row_index in enumerate(pending, start=1):
            if session_reviewed >= session_limit:
                break

            row = rows[row_index]
            display_row(
                row=row,
                batch_name=batch_path.stem,
                batch_position=local_position,
                batch_total=len(pending),
                session_position=session_reviewed + 1,
                session_total=session_limit,
            )
            action = prompt_action()

            if action == "q":
                remaining = sum(
                    len(pending_indices(existing_rows))
                    for _, existing_rows, _, _, _ in batch_state
                )
                print(f"Dung phien review. Con {remaining} dong chua review.")
                return 0
            if action == "s":
                continue
            if action == "a":
                apply_accept_auto(row)
            elif action == "d":
                apply_drop(row)
            elif action == "e":
                apply_manual_edit(row)

            write_rows(target_path, rows, fieldnames)
            session_reviewed += 1
            batch_remaining = len(pending_indices(rows))
            print(
                f"Da luu vao {target_path.name}. "
                f"Con {batch_remaining} dong chua review trong batch {batch_path.stem}."
            )

    remaining = 0
    for batch_path in batch_files:
        rows, _, _ = load_batch_rows(batch_path, output_dir)
        remaining += len(pending_indices(rows))

    print(
        f"Ket thuc phien. Da review {session_reviewed} dong. "
        f"Con {remaining} dong chua review trong tap batch."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
