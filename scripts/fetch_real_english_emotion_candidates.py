#!/usr/bin/env python3
"""Fetch real English emotion candidate data for the 150k data-centric rebuild.

The script prefers public human-labeled emotion datasets and writes normalized
CSV candidates under `data/raw/english_emotion_candidates/`. It can also export
Sentiment140 tweets as teacher-label candidates; those rows intentionally do
not enter training until a teacher model assigns emotion probabilities.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import urllib.request
import zipfile
from pathlib import Path
from typing import Iterable


TWEETEVAL_BASE = "https://raw.githubusercontent.com/cardiffnlp/tweeteval/main/datasets/emotion"
GOEMOTIONS_BASE = "https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data"
SENTIMENT140_URL = "http://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip"

TWEETEVAL_LABELS = {"0": "anger", "1": "joy", "2": "optimism", "3": "sadness"}
DAIR_LABELS = {"0": "sadness", "1": "joy", "2": "love", "3": "anger", "4": "fear", "5": "surprise"}
SENTIMENT140_LABELS = {"0": "negative", "2": "neutral", "4": "positive"}

GOEMOTIONS_COARSE_MAP = {
    "admiration": "joy",
    "amusement": "joy",
    "anger": "anger",
    "annoyance": "anger",
    "approval": "joy",
    "caring": "love",
    "confusion": "surprise",
    "curiosity": "surprise",
    "desire": "love",
    "disappointment": "sadness",
    "disapproval": "anger",
    "disgust": "disgust",
    "embarrassment": "sadness",
    "excitement": "joy",
    "fear": "fear",
    "gratitude": "joy",
    "grief": "sadness",
    "joy": "joy",
    "love": "love",
    "nervousness": "fear",
    "optimism": "optimism",
    "pride": "joy",
    "realization": "surprise",
    "relief": "joy",
    "remorse": "sadness",
    "sadness": "sadness",
    "surprise": "surprise",
    "neutral": "neutral",
}

FIELDNAMES = [
    "id",
    "source_platform",
    "source_dataset",
    "source_split",
    "source_url",
    "source_record_id",
    "text",
    "cleaned_text",
    "label_name",
    "confidence",
    "label_tier",
    "annotation_method",
]


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def stable_id(prefix: str, text: str, source_id: str) -> str:
    digest = hashlib.sha1(f"{prefix}|{source_id}|{text}".encode("utf-8")).hexdigest()[:14]
    return f"{prefix}_{digest}"


def download(url: str, path: Path, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        return
    with urllib.request.urlopen(url, timeout=180) as response:
        path.write_bytes(response.read())


def write_rows(path: Path, rows: Iterable[dict[str, str]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    seen: set[str] = set()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            text_key = row["cleaned_text"].lower()
            if not text_key or text_key in seen:
                continue
            seen.add(text_key)
            writer.writerow({field: row.get(field, "") for field in FIELDNAMES})
            count += 1
    return count


def candidate_row(
    *,
    prefix: str,
    source_platform: str,
    source_dataset: str,
    source_split: str,
    source_url: str,
    source_record_id: str,
    text: str,
    label_name: str,
    confidence: float,
    label_tier: str,
    annotation_method: str,
) -> dict[str, str]:
    cleaned = clean_text(text)
    return {
        "id": stable_id(prefix, cleaned, source_record_id),
        "source_platform": source_platform,
        "source_dataset": source_dataset,
        "source_split": source_split,
        "source_url": source_url,
        "source_record_id": source_record_id,
        "text": cleaned,
        "cleaned_text": cleaned,
        "label_name": label_name,
        "confidence": f"{confidence:.4f}",
        "label_tier": label_tier,
        "annotation_method": annotation_method,
    }


def fetch_tweeteval(raw_dir: Path, out_dir: Path, force: bool) -> int:
    rows: list[dict[str, str]] = []
    for split in ("train", "val", "test"):
        text_path = raw_dir / "tweeteval" / f"{split}_text.txt"
        label_path = raw_dir / "tweeteval" / f"{split}_labels.txt"
        download(f"{TWEETEVAL_BASE}/{split}_text.txt", text_path, force)
        download(f"{TWEETEVAL_BASE}/{split}_labels.txt", label_path, force)
        texts = text_path.read_text(encoding="utf-8").splitlines()
        labels = label_path.read_text(encoding="utf-8").splitlines()
        for index, (text, label_id) in enumerate(zip(texts, labels, strict=True)):
            rows.append(
                candidate_row(
                    prefix="twc",
                    source_platform="twitter",
                    source_dataset="TweetEval emotion / SemEval-2018 Affect in Tweets",
                    source_split="validation" if split == "val" else split,
                    source_url="https://github.com/cardiffnlp/tweeteval",
                    source_record_id=f"{split}-{index}",
                    text=text,
                    label_name=TWEETEVAL_LABELS[label_id.strip()],
                    confidence=1.0,
                    label_tier="gold",
                    annotation_method="public_human_annotation",
                )
            )
    return write_rows(out_dir / "tweeteval_candidates.csv", rows)


def fetch_goemotions(raw_dir: Path, out_dir: Path, force: bool) -> int:
    emotions_path = raw_dir / "goemotions" / "emotions.txt"
    download(f"{GOEMOTIONS_BASE}/emotions.txt", emotions_path, force)
    emotions = emotions_path.read_text(encoding="utf-8").splitlines()
    rows: list[dict[str, str]] = []
    for split in ("train", "dev", "test"):
        path = raw_dir / "goemotions" / f"{split}.tsv"
        download(f"{GOEMOTIONS_BASE}/{split}.tsv", path, force)
        split_name = "validation" if split == "dev" else split
        with path.open(encoding="utf-8") as handle:
            for line_no, line in enumerate(handle):
                parts = line.rstrip("\n").split("\t")
                if len(parts) < 3:
                    continue
                text, label_ids, source_id = parts[0], parts[1], parts[2]
                fine = [emotions[int(item)] for item in label_ids.split(",")]
                coarse = sorted({GOEMOTIONS_COARSE_MAP[item] for item in fine})
                label = "neutral" if coarse == ["neutral"] else coarse[0]
                rows.append(
                    candidate_row(
                        prefix="rdc",
                        source_platform="reddit",
                        source_dataset="GoEmotions simplified",
                        source_split=split_name,
                        source_url="https://github.com/google-research/google-research/tree/master/goemotions",
                        source_record_id=source_id or f"{split}-{line_no}",
                        text=text,
                        label_name=label,
                        confidence=1.0,
                        label_tier="gold",
                        annotation_method="public_human_annotation",
                    )
                )
    return write_rows(out_dir / "goemotions_candidates.csv", rows)


def fetch_dair_with_datasets(out_dir: Path) -> int:
    try:
        from datasets import load_dataset
    except Exception as exc:
        print(f"Warning: datasets package unavailable; skipping DAIR Emotion: {exc}")
        return 0

    rows: list[dict[str, str]] = []
    loaded = None
    for config in ("unsplit", None):
        try:
            loaded = load_dataset("dair-ai/emotion", config) if config else load_dataset("dair-ai/emotion")
            break
        except Exception as exc:
            print(f"Warning: could not load DAIR config {config}: {exc}")
    if loaded is None:
        return 0

    for split_name, split_data in loaded.items():
        normalized_split = "validation" if split_name in {"validation", "dev"} else str(split_name)
        for index, item in enumerate(split_data):
            label_id = str(item.get("label", ""))
            label = DAIR_LABELS.get(label_id, "")
            if not label:
                continue
            rows.append(
                candidate_row(
                    prefix="dairc",
                    source_platform="twitter",
                    source_dataset="DAIR Emotion",
                    source_split=normalized_split,
                    source_url="https://huggingface.co/datasets/dair-ai/emotion",
                    source_record_id=f"{split_name}-{index}",
                    text=str(item.get("text", "")),
                    label_name=label,
                    confidence=1.0,
                    label_tier="gold",
                    annotation_method="public_human_annotation",
                )
            )
    return write_rows(out_dir / "dair_emotion_candidates.csv", rows)


def export_sentiment140_candidates(raw_dir: Path, out_dir: Path, force: bool, limit: int) -> int:
    archive_path = raw_dir / "sentiment140" / "trainingandtestdata.zip"
    download(SENTIMENT140_URL, archive_path, force)
    rows: list[dict[str, str]] = []
    per_sentiment: dict[str, int] = {"0": 0, "2": 0, "4": 0}
    per_label_limit = max(1, limit // 3)
    with zipfile.ZipFile(archive_path) as archive:
        with archive.open("training.1600000.processed.noemoticon.csv") as raw:
            reader = csv.reader((line.decode("latin-1") for line in raw))
            for index, record in enumerate(reader):
                if len(record) < 6:
                    continue
                sentiment, record_id, _date, _query, user, text = record[:6]
                if sentiment not in per_sentiment or per_sentiment[sentiment] >= per_label_limit:
                    continue
                per_sentiment[sentiment] += 1
                rows.append(
                    candidate_row(
                        prefix="s140c",
                        source_platform="twitter",
                        source_dataset=f"Sentiment140 teacher candidate ({SENTIMENT140_LABELS[sentiment]})",
                        source_split="train",
                        source_url="http://help.sentiment140.com/for-students/",
                        source_record_id=record_id or f"{user}-{index}",
                        text=text,
                        label_name="",
                        confidence=0.0,
                        label_tier="silver_candidate",
                        annotation_method="requires_teacher_labeling",
                    )
                )
                if sum(per_sentiment.values()) >= limit:
                    break
    return write_rows(out_dir / "sentiment140_teacher_candidates.csv", rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", default="data/raw/english_emotion_sources")
    parser.add_argument("--out-dir", default="data/raw/english_emotion_candidates")
    parser.add_argument("--force-download", action="store_true")
    parser.add_argument("--skip-tweeteval", action="store_true")
    parser.add_argument("--skip-goemotions", action="store_true")
    parser.add_argument("--skip-dair", action="store_true")
    parser.add_argument("--include-sentiment140", action="store_true")
    parser.add_argument("--sentiment140-limit", type=int, default=60000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    counts: dict[str, int] = {}
    if not args.skip_tweeteval:
        counts["tweeteval"] = fetch_tweeteval(raw_dir, out_dir, args.force_download)
    if not args.skip_goemotions:
        counts["goemotions"] = fetch_goemotions(raw_dir, out_dir, args.force_download)
    if not args.skip_dair:
        counts["dair"] = fetch_dair_with_datasets(out_dir)
    if args.include_sentiment140:
        counts["sentiment140_teacher_candidates"] = export_sentiment140_candidates(
            raw_dir,
            out_dir,
            args.force_download,
            args.sentiment140_limit,
        )

    print("Candidate files written:")
    for source, count in counts.items():
        print(f"- {source}: {count} rows")
    print(f"Output directory: {out_dir}")


if __name__ == "__main__":
    main()
