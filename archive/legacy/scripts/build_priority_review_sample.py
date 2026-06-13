#!/usr/bin/env python3
"""Build a focused high-value review sample from the 16k queue."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


DEFAULT_BATCH_FIELDS = [
    "id",
    "source",
    "app_name",
    "app_id",
    "review_id",
    "review_date",
    "score",
    "thumbs_up_count",
    "sort",
    "lang",
    "country",
    "raw_text",
    "cleaned_text",
    "sentiment",
    "user_need",
    "note",
    "label_source",
    "sentiment_rule",
    "user_need_rule",
    "review_flags",
    "review_priority",
    "primary_flag",
    "manual_sentiment",
    "manual_user_need",
    "review_decision",
    "reviewer_note",
    "priority_score",
    "priority_bucket",
    "priority_reasons",
]

BUG_KEYWORDS = {
    "lỗi",
    "loi",
    "bug",
    "treo",
    "lag",
    "đơ",
    "do",
    "crash",
    "không vào",
    "khong vao",
    "không đăng",
    "khong dang",
    "không thể",
    "khong the",
    "không được",
    "khong duoc",
    "sập",
    "sap",
    "đứng app",
    "timeout",
}

FEATURE_KEYWORDS = {
    "thêm",
    "them",
    "mong",
    "đề nghị",
    "de nghi",
    "nên có",
    "nen co",
    "cần có",
    "can co",
    "bổ sung",
    "bo sung",
}

SUPPORT_KEYWORDS = {
    "hỗ trợ",
    "ho tro",
    "giúp",
    "giup",
    "tại sao",
    "tai sao",
    "làm sao",
    "lam sao",
    "cách",
    "liên hệ",
    "lien he",
}

SERVICE_KEYWORDS = {
    "chăm sóc",
    "cham soc",
    "dịch vụ",
    "dich vu",
    "nhân viên",
    "nhan vien",
    "hoàn tiền",
    "hoan tien",
    "ship",
    "giao hàng",
    "giao hang",
    "tổng đài",
    "tong dai",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def infer_default_input(root: Path) -> Path:
    merged = root / "annotations" / "google_play_reviews_corpus_16k_review_queue_merged.csv"
    if merged.exists():
        return merged
    return root / "annotations" / "google_play_reviews_corpus_16k_review_queue_prefilled.csv"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", (text or "").lower())


def contains_any(text: str, keywords: set[str]) -> bool:
    lowered = (text or "").lower()
    return any(keyword in lowered for keyword in keywords)


def count_word_tokens(text: str) -> int:
    return len(tokenize(text))


def safe_int(value: str, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def classify_row(row: dict[str, str]) -> tuple[int, str, list[str]]:
    score = 0
    reasons: list[str] = []
    text = row.get("cleaned_text", "") or row.get("raw_text", "")
    user_need = (row.get("user_need") or "").strip()
    sentiment = (row.get("sentiment") or "").strip()
    primary_flag = (row.get("primary_flag") or "").strip()
    review_priority = safe_int(row.get("review_priority"), default=99)
    review_flags = (row.get("review_flags") or "").strip().split(";")
    word_count = count_word_tokens(text)
    score_value = safe_int(row.get("score"), default=0)

    if primary_flag == "mixed_signal":
        score += 120
        reasons.append("mixed_signal")
    elif primary_flag == "long_review":
        score += 70
        reasons.append("long_review")
    elif primary_flag == "needs_manual_review":
        score += 45
        reasons.append("needs_manual_review")
    elif primary_flag == "possible_spam":
        score += 80
        reasons.append("possible_spam")

    if user_need == "support_need":
        score += 95
        reasons.append("rare_support_need")
    elif user_need == "feature_request":
        score += 90
        reasons.append("rare_feature_request")
    elif user_need == "bug_report":
        score += 75
        reasons.append("bug_report")
    elif user_need == "service_complaint":
        score += 70
        reasons.append("service_complaint")
    elif user_need == "other":
        score += 15

    if review_priority < 99:
        score += max(0, 30 - review_priority * 5)
        reasons.append(f"review_priority_{review_priority}")

    if len([flag for flag in review_flags if flag.strip()]) > 1:
        score += 20
        reasons.append("multi_flag")

    if word_count >= 10:
        score += min(35, word_count // 3)
        reasons.append("informative_length")
    elif word_count <= 3:
        score -= 10
        reasons.append("very_short")

    bug_signal = contains_any(text, BUG_KEYWORDS)
    feature_signal = contains_any(text, FEATURE_KEYWORDS)
    support_signal = contains_any(text, SUPPORT_KEYWORDS) or "?" in text
    service_signal = contains_any(text, SERVICE_KEYWORDS)

    signal_count = sum(bool(item) for item in [bug_signal, feature_signal, support_signal, service_signal])
    if signal_count >= 2:
        score += 30
        reasons.append("multi_intent_signal")

    if user_need == "other" and bug_signal:
        score += 70
        reasons.append("other_but_bug_signal")
    if user_need == "other" and feature_signal:
        score += 65
        reasons.append("other_but_feature_signal")
    if user_need == "other" and support_signal:
        score += 65
        reasons.append("other_but_support_signal")
    if user_need == "other" and service_signal:
        score += 55
        reasons.append("other_but_service_signal")

    if user_need == "service_complaint" and bug_signal:
        score += 35
        reasons.append("service_vs_bug_ambiguity")
    if user_need == "bug_report" and feature_signal:
        score += 35
        reasons.append("bug_vs_feature_ambiguity")
    if user_need == "feature_request" and bug_signal:
        score += 35
        reasons.append("feature_vs_bug_ambiguity")

    if sentiment == "negative" and score_value >= 4:
        score += 25
        reasons.append("score_text_mismatch")
    if sentiment == "positive" and score_value <= 2:
        score += 25
        reasons.append("score_text_mismatch")

    if score >= 220:
        bucket = "critical_ambiguity"
    elif score >= 170:
        bucket = "high_value"
    elif score >= 120:
        bucket = "useful"
    else:
        bucket = "fallback"

    return score, bucket, reasons


def round_robin_select(rows: list[dict[str, str]], limit: int) -> list[dict[str, str]]:
    if limit <= 0 or not rows:
        return []

    app_groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        app_groups[row.get("app_name", "")].append(row)

    for app_rows in app_groups.values():
        app_rows.sort(
            key=lambda row: (
                -safe_int(row.get("priority_score"), 0),
                safe_int(row.get("review_priority"), 99),
                safe_int(row.get("id"), 0),
            )
        )

    ordered_apps = sorted(app_groups)
    selected: list[dict[str, str]] = []
    selected_ids: set[str] = set()

    while len(selected) < limit:
        progressed = False
        for app_name in ordered_apps:
            queue = app_groups[app_name]
            while queue and queue[0].get("id", "") in selected_ids:
                queue.pop(0)
            if not queue:
                continue
            row = queue.pop(0)
            selected.append(row)
            selected_ids.add(row.get("id", ""))
            progressed = True
            if len(selected) >= limit:
                break
        if not progressed:
            break

    return selected


def select_rows(rows: list[dict[str, str]], target_size: int) -> list[dict[str, str]]:
    pending_rows = [row for row in rows if not (row.get("review_decision") or "").strip()]

    enriched: list[dict[str, str]] = []
    for row in pending_rows:
        score, bucket, reasons = classify_row(row)
        copied = dict(row)
        copied["priority_score"] = str(score)
        copied["priority_bucket"] = bucket
        copied["priority_reasons"] = ";".join(reasons)
        enriched.append(copied)

    by_need: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in enriched:
        by_need[row.get("user_need", "")].append(row)

    selected: list[dict[str, str]] = []
    selected_ids: set[str] = set()

    quotas = {
        "support_need": 80,
        "feature_request": 160,
        "bug_report": 160,
        "service_complaint": 200,
    }

    for label in ["support_need", "feature_request", "bug_report", "service_complaint"]:
        rows_for_label = by_need.get(label, [])
        take = min(len(rows_for_label), quotas[label], target_size - len(selected))
        chosen = round_robin_select(rows_for_label, take)
        for row in chosen:
            row_id = row.get("id", "")
            if row_id not in selected_ids:
                selected.append(row)
                selected_ids.add(row_id)
        if len(selected) >= target_size:
            return selected[:target_size]

    remaining_pool = [row for row in enriched if row.get("id", "") not in selected_ids]
    filler = round_robin_select(remaining_pool, target_size - len(selected))
    for row in filler:
        row_id = row.get("id", "")
        if row_id not in selected_ids:
            selected.append(row)
            selected_ids.add(row_id)

    return selected


def write_batches(rows: list[dict[str, str]], output_dir: Path, batch_size: int) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    batch_paths: list[Path] = []
    for batch_index, start in enumerate(range(0, len(rows), batch_size), start=1):
        batch_rows = rows[start : start + batch_size]
        batch_path = output_dir / f"batch_{batch_index:03d}.csv"
        write_rows(batch_path, batch_rows, DEFAULT_BATCH_FIELDS)
        batch_paths.append(batch_path)
    return batch_paths


def write_report(path: Path, selected_rows: list[dict[str, str]], input_path: Path, batch_paths: list[Path]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    by_app = Counter(row.get("app_name", "") for row in selected_rows)
    by_need = Counter(row.get("user_need", "") for row in selected_rows)
    by_bucket = Counter(row.get("priority_bucket", "") for row in selected_rows)
    by_flag = Counter(row.get("primary_flag", "") for row in selected_rows)

    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Mau 1000 dong uu tien de review\n\n")
        handle.write(f"- Nguon queue: `{input_path}`\n")
        handle.write(f"- So dong duoc chon: `{len(selected_rows)}`\n")
        handle.write(f"- So batch tao ra: `{len(batch_paths)}`\n\n")

        handle.write("## Phan bo theo app\n\n")
        for app_name, count in sorted(by_app.items()):
            handle.write(f"- `{app_name}`: `{count}`\n")

        handle.write("\n## Phan bo theo user_need heuristic\n\n")
        for label, count in sorted(by_need.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Phan bo theo priority_bucket\n\n")
        for label, count in sorted(by_bucket.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Phan bo theo primary_flag\n\n")
        for label, count in sorted(by_flag.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Cach dung\n\n")
        handle.write("```bash\n")
        handle.write("./.mlops-venv/bin/python scripts/review_all_batches.py \\\n")
        handle.write("  --input-dir annotations/priority_review_1000_batches \\\n")
        handle.write("  --output-dir annotations/priority_review_1000_batches_reviewed\n")
        handle.write("```\n\n")
        handle.write("Sau khi review xong, merge vao queue chinh bang:\n\n")
        handle.write("```bash\n")
        handle.write("./.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py \\\n")
        handle.write("  --reviewed-dir annotations/priority_review_1000_batches_reviewed \\\n")
        handle.write("  --output annotations/google_play_reviews_corpus_16k_review_queue_priority_merged.csv\n")
        handle.write("```\n")


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(infer_default_input(root)),
        help="Queue CSV to sample from. Defaults to merged queue when available.",
    )
    parser.add_argument(
        "--target-size",
        type=int,
        default=1000,
        help="Number of rows to include in the focused review sample.",
    )
    parser.add_argument(
        "--sample-output",
        default=str(root / "annotations" / "google_play_reviews_priority_review_1000.csv"),
        help="CSV path for the selected review sample.",
    )
    parser.add_argument(
        "--batch-dir",
        default=str(root / "annotations" / "priority_review_1000_batches"),
        help="Directory for review batches built from the sample.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=200,
        help="Rows per review batch.",
    )
    parser.add_argument(
        "--report",
        default=str(root / "reports" / "google_play_reviews_priority_review_1000.md"),
        help="Markdown report summarizing the selected sample.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    rows = read_rows(input_path)
    selected_rows = select_rows(rows, args.target_size)

    if not selected_rows:
        raise SystemExit("Khong tim thay dong pending nao de chon.")

    write_rows(Path(args.sample_output), selected_rows, DEFAULT_BATCH_FIELDS)
    batch_paths = write_batches(selected_rows, Path(args.batch_dir), args.batch_size)
    write_report(Path(args.report), selected_rows, input_path, batch_paths)

    print(f"Input queue: {input_path}")
    print(f"Selected rows: {len(selected_rows)}")
    print(f"Sample output: {args.sample_output}")
    print(f"Batch dir: {args.batch_dir}")
    print(f"Batch count: {len(batch_paths)}")
    print(f"Report: {args.report}")


if __name__ == "__main__":
    main()
