#!/usr/bin/env python3
"""Fetch a larger real-review corpus from one or more Google Play apps."""

from __future__ import annotations

import argparse
import csv
import time
from collections import Counter
from pathlib import Path

from google_play_scraper import Sort, reviews


DEFAULT_APP = ("com.mservice.momotransfer", "MoMo")
RAW_FIELDNAMES = [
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
]
ANNOTATION_FIELDNAMES = RAW_FIELDNAMES + [
    "sentiment",
    "user_need",
    "note",
]


def clean_text(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split()).strip()


def has_enough_content(text: str, min_words: int) -> bool:
    return len(text.split()) >= min_words


def read_app_specs(app_ids: list[str], app_file: str | None) -> list[tuple[str, str]]:
    specs: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add_spec(app_id: str, app_name: str) -> None:
        cleaned_app_id = app_id.strip()
        if not cleaned_app_id or cleaned_app_id in seen:
            return
        seen.add(cleaned_app_id)
        specs.append((cleaned_app_id, app_name.strip() or cleaned_app_id))

    for value in app_ids:
        if "=" in value:
            app_id, app_name = value.split("=", 1)
        else:
            app_id, app_name = value, value
        add_spec(app_id, app_name)

    if app_file:
        with Path(app_file).open(newline="", encoding="utf-8") as handle:
            reader = csv.reader(line for line in handle if line.strip() and not line.lstrip().startswith("#"))
            for row in reader:
                if not row:
                    continue
                app_id = row[0]
                app_name = row[1] if len(row) > 1 else row[0]
                add_spec(app_id, app_name)

    if not specs:
        specs.append(DEFAULT_APP)
    return specs


def fetch_rows_for_app(
    app_id: str,
    app_name: str,
    *,
    target_count: int,
    lang: str,
    country: str,
    sort_name: str,
    batch_size: int,
    min_words: int,
    sleep_seconds: float,
    global_seen_texts: set[str],
) -> tuple[list[dict], Counter]:
    sort_value = Sort.NEWEST if sort_name == "newest" else Sort.MOST_RELEVANT
    continuation_token = None
    kept_rows: list[dict] = []
    seen_review_ids: set[str] = set()
    stats = Counter()

    while len(kept_rows) < target_count:
        remaining = target_count - len(kept_rows)
        request_count = min(batch_size, max(remaining, 1))
        items, continuation_token = reviews(
            app_id,
            lang=lang,
            country=country,
            sort=sort_value,
            count=request_count,
            continuation_token=continuation_token,
        )
        if not items:
            break

        stats["fetched"] += len(items)
        for item in items:
            raw_text = item.get("content", "") or ""
            cleaned_text = clean_text(raw_text)
            if not cleaned_text:
                stats["empty_text"] += 1
                continue
            if not has_enough_content(cleaned_text, min_words):
                stats["too_short"] += 1
                continue

            review_id = item.get("reviewId", "") or ""
            if review_id and review_id in seen_review_ids:
                stats["duplicate_review_id"] += 1
                continue

            dedupe_key = cleaned_text.casefold()
            if dedupe_key in global_seen_texts:
                stats["duplicate_text"] += 1
                continue

            seen_review_ids.add(review_id)
            global_seen_texts.add(dedupe_key)
            kept_rows.append(
                {
                    "source": "google_play",
                    "app_name": app_name,
                    "app_id": app_id,
                    "review_id": review_id,
                    "review_date": item.get("at", "").isoformat() if item.get("at") else "",
                    "score": item.get("score", ""),
                    "thumbs_up_count": item.get("thumbsUpCount", 0),
                    "sort": sort_name,
                    "lang": lang,
                    "country": country,
                    "raw_text": raw_text,
                    "cleaned_text": cleaned_text,
                }
            )
            stats["kept"] += 1

            if len(kept_rows) >= target_count:
                break

        if continuation_token is None:
            break
        if sleep_seconds > 0:
            time.sleep(sleep_seconds)

    return kept_rows, stats


def write_raw_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RAW_FIELDNAMES)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            writer.writerow({"id": idx, **row})


def write_annotation_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ANNOTATION_FIELDNAMES)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            writer.writerow(
                {
                    "id": idx,
                    **row,
                    "sentiment": "",
                    "user_need": "",
                    "note": "",
                }
            )


def write_report(path: Path, app_stats: list[dict], total_rows: int, args: argparse.Namespace) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Tong hop thu thap review Google Play\n\n")
        handle.write(f"- So app da crawl: `{len(app_stats)}`\n")
        handle.write(f"- Muc tieu moi app: `{args.per_app_count}` review giu lai\n")
        handle.write(f"- Tong review giu lai: `{total_rows}`\n")
        handle.write(f"- Ngon ngu / Quoc gia: `{args.lang}` / `{args.country}`\n")
        handle.write(f"- Thu tu lay review: `{args.sort}`\n")
        handle.write(f"- So tu toi thieu moi review: `{args.min_words}`\n\n")

        handle.write("## Theo tung app\n\n")
        handle.write("| App | App ID | Fetched | Kept | Too short | Duplicate text | Duplicate review ID |\n")
        handle.write("|---|---|---:|---:|---:|---:|---:|\n")
        for item in app_stats:
            handle.write(
                f"| `{item['app_name']}` | `{item['app_id']}` | {item['fetched']} | "
                f"{item['kept']} | {item['too_short']} | {item['duplicate_text']} | "
                f"{item['duplicate_review_id']} |\n"
            )

        handle.write("\n## Goi y buoc tiep theo\n\n")
        handle.write("1. Auto-label bo annotation-ready bang `scripts/auto_label_momo_dataset.py` voi duong dan moi.\n")
        handle.write("2. Tao review queue thu cong cho cac dong bi danh dau.\n")
        handle.write("3. Finalize thanh bo candidate/gold, sau do train lai baseline va so sanh.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--app-id",
        action="append",
        default=[],
        help="Google Play app id, or app_id=app_name. Repeat for multiple apps.",
    )
    parser.add_argument(
        "--app-file",
        help="CSV file with app_id,app_name rows. Lines starting with # are ignored.",
    )
    parser.add_argument(
        "--per-app-count",
        type=int,
        default=2000,
        help="Target number of kept reviews per app after filtering.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=200,
        help="Number of reviews requested per Google Play API call.",
    )
    parser.add_argument("--lang", default="vi", help="Review language.")
    parser.add_argument("--country", default="vn", help="Country store.")
    parser.add_argument(
        "--sort",
        choices=["newest", "most_relevant"],
        default="newest",
        help="Review ordering.",
    )
    parser.add_argument(
        "--min-words",
        type=int,
        default=3,
        help="Minimum number of words required to keep a review.",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=0.3,
        help="Delay between paginated requests.",
    )
    parser.add_argument(
        "--raw-output",
        default="data/raw/google_play_reviews_corpus.csv",
        help="Output path for cleaned raw reviews.",
    )
    parser.add_argument(
        "--annotation-output",
        default="annotations/google_play_reviews_corpus.csv",
        help="Output path for annotation-ready reviews.",
    )
    parser.add_argument(
        "--report",
        default="reports/google_play_corpus_summary.md",
        help="Markdown summary report output.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    specs = read_app_specs(args.app_id, args.app_file)
    all_rows: list[dict] = []
    app_stats: list[dict] = []
    global_seen_texts: set[str] = set()

    for app_id, app_name in specs:
        rows, stats = fetch_rows_for_app(
            app_id,
            app_name,
            target_count=args.per_app_count,
            lang=args.lang,
            country=args.country,
            sort_name=args.sort,
            batch_size=args.batch_size,
            min_words=args.min_words,
            sleep_seconds=args.sleep_seconds,
            global_seen_texts=global_seen_texts,
        )
        all_rows.extend(rows)
        app_stats.append(
            {
                "app_id": app_id,
                "app_name": app_name,
                "fetched": stats.get("fetched", 0),
                "kept": stats.get("kept", 0),
                "too_short": stats.get("too_short", 0),
                "duplicate_text": stats.get("duplicate_text", 0),
                "duplicate_review_id": stats.get("duplicate_review_id", 0),
            }
        )

    write_raw_csv(Path(args.raw_output), all_rows)
    write_annotation_csv(Path(args.annotation_output), all_rows)
    write_report(Path(args.report), app_stats, len(all_rows), args)

    print(f"Apps processed: {len(specs)}")
    print(f"Kept rows: {len(all_rows)}")
    print(f"Raw output: {args.raw_output}")
    print(f"Annotation output: {args.annotation_output}")
    print(f"Summary report: {args.report}")


if __name__ == "__main__":
    main()
