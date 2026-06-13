#!/usr/bin/env python3
"""Fetch Google Play reviews for MoMo and export raw + annotation-ready CSV files."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from google_play_scraper import Sort, reviews


APP_ID = "com.mservice.momotransfer"
APP_NAME = "MoMo"
SOURCE = "google_play"


def clean_text(text: str) -> str:
    text = text.replace("\r", " ").replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def has_enough_content(text: str, min_words: int) -> bool:
    return len(text.split()) >= min_words


def fetch_reviews(count: int, lang: str, country: str, sort: Sort) -> list[dict]:
    items, _ = reviews(
        APP_ID,
        lang=lang,
        country=country,
        sort=sort,
        count=count,
    )
    return items


def dedupe_and_filter(items: list[dict], min_words: int) -> list[dict]:
    deduped: list[dict] = []
    seen_texts: set[str] = set()

    for item in items:
        raw_text = item.get("content", "") or ""
        cleaned = clean_text(raw_text)
        if not cleaned or not has_enough_content(cleaned, min_words):
            continue
        key = cleaned.casefold()
        if key in seen_texts:
            continue
        seen_texts.add(key)
        deduped.append(
            {
                "review_id": item.get("reviewId", ""),
                "review_date": item.get("at", "").isoformat() if item.get("at") else "",
                "score": item.get("score", ""),
                "thumbs_up_count": item.get("thumbsUpCount", 0),
                "raw_text": raw_text,
                "cleaned_text": cleaned,
            }
        )

    return deduped


def write_raw_csv(rows: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "source",
        "app_name",
        "app_id",
        "review_id",
        "review_date",
        "score",
        "thumbs_up_count",
        "raw_text",
        "cleaned_text",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            writer.writerow(
                {
                    "id": idx,
                    "source": SOURCE,
                    "app_name": APP_NAME,
                    "app_id": APP_ID,
                    **row,
                }
            )


def write_annotation_csv(rows: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "source",
        "app_name",
        "app_id",
        "review_id",
        "review_date",
        "score",
        "raw_text",
        "cleaned_text",
        "sentiment",
        "user_need",
        "note",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, row in enumerate(rows, start=1):
            writer.writerow(
                {
                    "id": idx,
                    "source": SOURCE,
                    "app_name": APP_NAME,
                    "app_id": APP_ID,
                    "review_id": row["review_id"],
                    "review_date": row["review_date"],
                    "score": row["score"],
                    "raw_text": row["raw_text"],
                    "cleaned_text": row["cleaned_text"],
                    "sentiment": "",
                    "user_need": "",
                    "note": "",
                }
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=300, help="Number of reviews to request.")
    parser.add_argument(
        "--annotation-count",
        type=int,
        default=200,
        help="Number of cleaned reviews to export for manual annotation.",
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
        help="Minimum number of words to keep a review.",
    )
    parser.add_argument(
        "--raw-output",
        default="data/raw/momo_google_play_reviews.csv",
        help="Output path for raw review export.",
    )
    parser.add_argument(
        "--annotation-output",
        default="annotations/momo_pilot_dataset.csv",
        help="Output path for annotation-ready export.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    sort = Sort.NEWEST if args.sort == "newest" else Sort.MOST_RELEVANT

    raw_items = fetch_reviews(
        count=args.count,
        lang=args.lang,
        country=args.country,
        sort=sort,
    )
    cleaned_rows = dedupe_and_filter(raw_items, min_words=args.min_words)

    write_raw_csv(cleaned_rows, Path(args.raw_output))
    write_annotation_csv(cleaned_rows[: args.annotation_count], Path(args.annotation_output))

    print(f"Fetched {len(raw_items)} reviews from {APP_NAME} ({APP_ID}).")
    print(f"Kept {len(cleaned_rows)} cleaned, deduplicated reviews.")
    print(f"Raw export: {args.raw_output}")
    print(
        "Annotation export: "
        f"{args.annotation_output} ({min(len(cleaned_rows), args.annotation_count)} rows)"
    )


if __name__ == "__main__":
    main()
