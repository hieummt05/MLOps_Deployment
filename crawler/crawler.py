"""Crawler review Spotify trên Google Play, ghi ra CSV và đẩy vào DVC remote."""
from __future__ import annotations

import argparse
import csv
import logging
import os
import time
from pathlib import Path

from google_play_scraper import Sort, reviews

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("crawler")

DEFAULT_APP_ID = os.getenv("APP_ID", "com.spotify.music")
DEFAULT_LANG = os.getenv("LANG_CODE", "vi")
DEFAULT_COUNTRY = os.getenv("COUNTRY", "vn")
DEFAULT_OUT = os.getenv("OUT_PATH", "/data/spotify_reviews_raw.csv")


def crawl(app_id: str, lang: str, country: str, count: int, out: Path) -> int:
    log.info("Crawling %s lang=%s country=%s count=%d", app_id, lang, country, count)
    fetched, token = [], None
    while len(fetched) < count:
        batch, token = reviews(
            app_id, lang=lang, country=country,
            sort=Sort.NEWEST, count=min(200, count - len(fetched)),
            continuation_token=token,
        )
        if not batch:
            break
        fetched.extend(batch)
        if token is None:
            break
        time.sleep(0.5)

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["review_id", "user", "score", "at", "content"])
        for r in fetched:
            writer.writerow([
                r.get("reviewId"),
                r.get("userName"),
                r.get("score"),
                r.get("at").isoformat() if r.get("at") else "",
                (r.get("content") or "").replace("\n", " ").strip(),
            ])
    log.info("Wrote %d reviews to %s", len(fetched), out)
    return len(fetched)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-id", default=DEFAULT_APP_ID)
    parser.add_argument("--lang", default=DEFAULT_LANG)
    parser.add_argument("--country", default=DEFAULT_COUNTRY)
    parser.add_argument("--count", type=int, default=int(os.getenv("COUNT", "1000")))
    parser.add_argument("--out", default=DEFAULT_OUT)
    args = parser.parse_args()

    crawl(args.app_id, args.lang, args.country, args.count, Path(args.out))


if __name__ == "__main__":
    main()
