#!/usr/bin/env python3
"""Build a focused review sample for hard sentiment cases."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


FIELDS = [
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
    "sentiment_priority_score",
    "sentiment_priority_bucket",
    "sentiment_priority_reasons",
]

POSITIVE_CUES = {
    "tốt",
    "tot",
    "ổn",
    "on",
    "ok",
    "hài lòng",
    "hai long",
    "nhanh",
    "tiện",
    "tien",
    "tuyệt",
    "tuyet",
    "thích",
    "thich",
    "ổn áp",
}

NEGATIVE_CUES = {
    "tệ",
    "te",
    "lỗi",
    "loi",
    "lag",
    "chậm",
    "cham",
    "phiền",
    "phien",
    "bực",
    "buc",
    "không",
    "khong",
    "đơ",
    "do",
    "ngu",
    "rác",
    "rac",
    "ức",
    "uc",
    "treo",
    "khó chịu",
    "kho chiu",
}

MILD_SHORT_TEXTS = {
    "tạm được",
    "tam duoc",
    "bình thường",
    "binh thuong",
    "cũng được",
    "cung duoc",
    "khá ổn",
    "kha on",
    "ok thôi",
    "ok thoi",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def infer_default_input(root: Path) -> Path:
    return root / "annotations" / "google_play_reviews_corpus_16k_review_queue_v4_priority1000.csv"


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


def count_tokens(text: str) -> int:
    return len(tokenize(text))


def contains_any(text: str, cues: set[str]) -> bool:
    lowered = (text or "").lower()
    return any(cue in lowered for cue in cues)


def safe_int(value: str, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def classify_sentiment_row(row: dict[str, str]) -> tuple[int, str, list[str]]:
    score = 0
    reasons: list[str] = []
    text = row.get("cleaned_text", "") or row.get("raw_text", "")
    sentiment = (row.get("sentiment") or "").strip()
    primary_flag = (row.get("primary_flag") or "").strip()
    stars = safe_int(row.get("score"), 0)
    token_count = count_tokens(text)

    has_positive = contains_any(text, POSITIVE_CUES)
    has_negative = contains_any(text, NEGATIVE_CUES)
    has_mild_short = contains_any(text, MILD_SHORT_TEXTS)

    if primary_flag == "long_review":
        score += 40
        reasons.append("long_review")
    if primary_flag == "needs_manual_review":
        score += 25
        reasons.append("needs_manual_review")

    if sentiment == "negative" and stars >= 4:
        score += 120
        reasons.append("score_text_mismatch")
    if sentiment == "positive" and stars <= 2:
        score += 120
        reasons.append("score_text_mismatch")

    if sentiment == "negative" and has_positive:
        score += 90
        reasons.append("negative_with_positive_cue")
    if sentiment == "positive" and has_negative:
        score += 90
        reasons.append("positive_with_negative_cue")

    if has_positive and has_negative:
        score += 85
        reasons.append("mixed_polarity_cues")

    if sentiment == "neutral":
        score += 65
        reasons.append("rare_neutral_pending")
    elif sentiment == "positive":
        score += 55
        reasons.append("rare_positive_pending")

    if token_count <= 3:
        score += 55
        reasons.append("very_short_text")
    elif token_count <= 5:
        score += 40
        reasons.append("short_text")
    elif token_count >= 20:
        score += 30
        reasons.append("long_text")

    if has_mild_short:
        score += 60
        reasons.append("mild_short_phrase")

    if stars == 3:
        score += 25
        reasons.append("mid_star_rating")

    if score >= 180:
        bucket = "critical_sentiment"
    elif score >= 120:
        bucket = "high_value_sentiment"
    else:
        bucket = "useful_sentiment"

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
                -safe_int(row.get("sentiment_priority_score"), 0),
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

    critical_pool: list[dict[str, str]] = []
    positive_pool: list[dict[str, str]] = []
    neutral_pool: list[dict[str, str]] = []
    short_pool: list[dict[str, str]] = []
    mixed_pool: list[dict[str, str]] = []

    for row in pending_rows:
        score, bucket, reasons = classify_sentiment_row(row)
        copied = dict(row)
        copied["sentiment_priority_score"] = str(score)
        copied["sentiment_priority_bucket"] = bucket
        copied["sentiment_priority_reasons"] = ";".join(reasons)
        enriched.append(copied)

        reason_set = set(reasons)
        if "score_text_mismatch" in reason_set or "mixed_polarity_cues" in reason_set:
            critical_pool.append(copied)
        if copied.get("sentiment") == "positive":
            positive_pool.append(copied)
        if copied.get("sentiment") == "neutral":
            neutral_pool.append(copied)
        if "very_short_text" in reason_set or "short_text" in reason_set or "mild_short_phrase" in reason_set:
            short_pool.append(copied)
        if "negative_with_positive_cue" in reason_set or "positive_with_negative_cue" in reason_set:
            mixed_pool.append(copied)

    selected: list[dict[str, str]] = []
    selected_ids: set[str] = set()

    def extend(rows_subset: list[dict[str, str]], limit: int) -> None:
        chosen = round_robin_select(rows_subset, limit)
        for row in chosen:
            row_id = row.get("id", "")
            if row_id not in selected_ids and len(selected) < target_size:
                selected.append(row)
                selected_ids.add(row_id)

    extend(critical_pool, 160)
    extend(positive_pool, 90)
    extend(neutral_pool, 40)
    extend(mixed_pool, 120)
    extend(short_pool, 120)

    remaining = [row for row in enriched if row.get("id", "") not in selected_ids]
    remaining.sort(
        key=lambda row: (
            -safe_int(row.get("sentiment_priority_score"), 0),
            safe_int(row.get("review_priority"), 99),
            safe_int(row.get("id"), 0),
        )
    )
    extend(remaining, target_size - len(selected))

    return selected[:target_size]


def write_batches(rows: list[dict[str, str]], output_dir: Path, batch_size: int) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    batch_paths: list[Path] = []
    for batch_index, start in enumerate(range(0, len(rows), batch_size), start=1):
        batch_rows = rows[start : start + batch_size]
        batch_path = output_dir / f"batch_{batch_index:03d}.csv"
        write_rows(batch_path, batch_rows, FIELDS)
        batch_paths.append(batch_path)
    return batch_paths


def write_report(path: Path, selected_rows: list[dict[str, str]], input_path: Path, batch_paths: list[Path]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    by_app = Counter(row.get("app_name", "") for row in selected_rows)
    by_sentiment = Counter(row.get("sentiment", "") for row in selected_rows)
    by_bucket = Counter(row.get("sentiment_priority_bucket", "") for row in selected_rows)
    by_flag = Counter(row.get("primary_flag", "") for row in selected_rows)

    reason_counts = Counter()
    for row in selected_rows:
        for reason in (row.get("sentiment_priority_reasons", "") or "").split(";"):
            if reason:
                reason_counts[reason] += 1

    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Mau review bo sung cho sentiment\n\n")
        handle.write(f"- Nguon queue: `{input_path}`\n")
        handle.write(f"- So dong duoc chon: `{len(selected_rows)}`\n")
        handle.write(f"- So batch tao ra: `{len(batch_paths)}`\n\n")

        handle.write("## Phan bo theo app\n\n")
        for app_name, count in sorted(by_app.items()):
            handle.write(f"- `{app_name}`: `{count}`\n")

        handle.write("\n## Phan bo theo sentiment heuristic\n\n")
        for label, count in sorted(by_sentiment.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Phan bo theo priority bucket\n\n")
        for label, count in sorted(by_bucket.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Ly do chon pho bien\n\n")
        for label, count in reason_counts.most_common(10):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Phan bo theo primary_flag\n\n")
        for label, count in sorted(by_flag.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{label}`: `{count}`\n")

        handle.write("\n## Cach dung\n\n")
        handle.write("```bash\n")
        handle.write("./.mlops-venv/bin/python scripts/review_all_batches.py \\\n")
        handle.write("  --input-dir annotations/sentiment_review_500_batches \\\n")
        handle.write("  --output-dir annotations/sentiment_review_500_batches_reviewed\n")
        handle.write("```\n")


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default=str(infer_default_input(root)),
        help="Queue CSV to sample from.",
    )
    parser.add_argument(
        "--target-size",
        type=int,
        default=500,
        help="Number of rows to include in the focused sentiment review sample.",
    )
    parser.add_argument(
        "--sample-output",
        default=str(root / "annotations" / "google_play_reviews_sentiment_review_500.csv"),
        help="CSV path for the selected review sample.",
    )
    parser.add_argument(
        "--batch-dir",
        default=str(root / "annotations" / "sentiment_review_500_batches"),
        help="Directory for review batches built from the sample.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Rows per review batch.",
    )
    parser.add_argument(
        "--report",
        default=str(root / "reports" / "google_play_reviews_sentiment_review_500.md"),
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

    write_rows(Path(args.sample_output), selected_rows, FIELDS)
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
