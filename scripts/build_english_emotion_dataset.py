#!/usr/bin/env python3
"""Build a reproducible hybrid English emotion dataset.

Default output targets the active MLOps direction:
- data/processed/english_emotion_150k.csv
- model/dataset/english_emotion_train.csv
- annotations/english_emotion_review_queue.csv
- docs/reports/english_emotion_dataset_report.md

The builder uses gold public labels first, then optionally adds silver rows from
an external CSV or a deterministic weak-label source. Silver rows are explicitly
marked so papers/reports do not confuse them with human annotation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import urllib.request
from collections import Counter
from pathlib import Path


TWEETEVAL_BASE = "https://raw.githubusercontent.com/cardiffnlp/tweeteval/main/datasets/emotion"
GOEMOTIONS_BASE = "https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data"
SENTIMENT140_URL = "http://cs.stanford.edu/people/alecmgo/trainingandtestdata.zip"

TWEETEVAL_LABELS = {"0": "anger", "1": "joy", "2": "optimism", "3": "sadness"}
DAIR_LABELS = {"0": "sadness", "1": "joy", "2": "love", "3": "anger", "4": "fear", "5": "surprise"}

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

LABEL_TO_ID = {
    "anger": 0,
    "disgust": 1,
    "fear": 2,
    "joy": 3,
    "love": 4,
    "neutral": 5,
    "optimism": 6,
    "sadness": 7,
    "surprise": 8,
}

SENTIMENT_TO_EMOTION = {
    "0": ("sadness", 0.62),
    "2": ("neutral", 0.70),
    "4": ("joy", 0.62),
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
    "fine_emotions",
    "primary_emotion",
    "label_name",
    "label",
    "confidence",
    "label_tier",
    "annotation_method",
    "final_decision",
    "license_note",
]

MODEL_FIELDNAMES = [
    "id",
    "text",
    "cleaned_text",
    "label",
    "label_name",
    "source_platform",
    "source_dataset",
    "source_split",
    "confidence",
    "label_tier",
]

TIER_PRIORITY = {"gold": 0, "silver": 1, "review": 2}


def download(url: str, path: Path, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        return
    with urllib.request.urlopen(url, timeout=120) as response:
        path.write_bytes(response.read())


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def stable_id(prefix: str, text: str, source_id: str) -> str:
    digest = hashlib.sha1(f"{prefix}|{source_id}|{text}".encode("utf-8")).hexdigest()[:14]
    return f"{prefix}_{digest}"


def split_for_id(value: str) -> str:
    bucket = int(hashlib.sha1(value.encode("utf-8")).hexdigest()[:8], 16) % 100
    if bucket < 80:
        return "train"
    if bucket < 90:
        return "validation"
    return "test"


def row(
    *,
    prefix: str,
    source_platform: str,
    source_dataset: str,
    source_split: str,
    source_url: str,
    source_record_id: str,
    text: str,
    fine_emotions: str,
    label_name: str,
    confidence: float,
    label_tier: str,
    annotation_method: str,
    license_note: str,
    final_decision: str = "keep",
) -> dict:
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
        "fine_emotions": fine_emotions,
        "primary_emotion": label_name,
        "label_name": label_name,
        "label": LABEL_TO_ID[label_name],
        "confidence": f"{confidence:.4f}",
        "label_tier": label_tier,
        "annotation_method": annotation_method,
        "final_decision": final_decision,
        "license_note": license_note,
    }


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def load_tweeteval(raw_dir: Path, force: bool) -> list[dict]:
    rows: list[dict] = []
    for split in ("train", "val", "test"):
        text_path = raw_dir / "tweeteval" / f"{split}_text.txt"
        label_path = raw_dir / "tweeteval" / f"{split}_labels.txt"
        download(f"{TWEETEVAL_BASE}/{split}_text.txt", text_path, force)
        download(f"{TWEETEVAL_BASE}/{split}_labels.txt", label_path, force)
        for idx, (text, label_id) in enumerate(zip(read_lines(text_path), read_lines(label_path), strict=True)):
            label = TWEETEVAL_LABELS[label_id.strip()]
            rows.append(
                row(
                    prefix="tw",
                    source_platform="twitter",
                    source_dataset="TweetEval emotion / SemEval-2018 Affect in Tweets",
                    source_split="validation" if split == "val" else split,
                    source_url="https://github.com/cardiffnlp/tweeteval",
                    source_record_id=f"{split}-{idx}",
                    text=text,
                    fine_emotions=label,
                    label_name=label,
                    confidence=1.0,
                    label_tier="gold",
                    annotation_method="public_human_annotation",
                    license_note="Preserve TweetEval/SemEval citation and original task constraints.",
                )
            )
    return rows


def load_goemotions(raw_dir: Path, force: bool) -> list[dict]:
    emotions_path = raw_dir / "goemotions" / "emotions.txt"
    download(f"{GOEMOTIONS_BASE}/emotions.txt", emotions_path, force)
    emotions = read_lines(emotions_path)
    rows: list[dict] = []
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
                coarse_labels = sorted({GOEMOTIONS_COARSE_MAP[item] for item in fine})
                label = "neutral" if coarse_labels == ["neutral"] else coarse_labels[0]
                rows.append(
                    row(
                        prefix="rd",
                        source_platform="reddit",
                        source_dataset="GoEmotions simplified",
                        source_split=split_name,
                        source_url="https://github.com/google-research/google-research/tree/master/goemotions",
                        source_record_id=source_id or f"{split}-{line_no}",
                        text=text,
                        fine_emotions="|".join(fine),
                        label_name=label,
                        confidence=1.0,
                        label_tier="gold",
                        annotation_method="public_human_annotation",
                        license_note="Preserve GoEmotions citation and dataset limitations.",
                    )
                )
    return rows


def load_dair_emotion(raw_dir: Path, force: bool) -> list[dict]:
    """Load DAIR Emotion if Hugging Face datasets parquet is locally readable.

    This is optional: if pyarrow/fastparquet is absent or network layout changes,
    the builder skips it instead of failing the whole MLOps data pipeline.
    """
    try:
        import pandas as pd
    except Exception:
        return []

    rows: list[dict] = []
    files = {
        "train": "https://huggingface.co/datasets/dair-ai/emotion/resolve/main/data/train-00000-of-00001.parquet",
        "validation": "https://huggingface.co/datasets/dair-ai/emotion/resolve/main/data/validation-00000-of-00001.parquet",
        "test": "https://huggingface.co/datasets/dair-ai/emotion/resolve/main/data/test-00000-of-00001.parquet",
    }
    for split, url in files.items():
        path = raw_dir / "dair_emotion" / f"{split}.parquet"
        try:
            download(url, path, force)
            frame = pd.read_parquet(path)
        except Exception:
            continue
        for idx, item in frame.iterrows():
            label = DAIR_LABELS[str(int(item["label"]))]
            rows.append(
                row(
                    prefix="dair",
                    source_platform="twitter",
                    source_dataset="DAIR Emotion",
                    source_split=split,
                    source_url="https://huggingface.co/datasets/dair-ai/emotion",
                    source_record_id=f"{split}-{idx}",
                    text=str(item["text"]),
                    fine_emotions=label,
                    label_name=label,
                    confidence=1.0,
                    label_tier="gold",
                    annotation_method="public_human_annotation",
                    license_note="Preserve DAIR Emotion dataset citation and limitations.",
                )
            )
    return rows


def lexical_weak_label(text: str) -> tuple[str, float]:
    lower = f" {text.lower()} "
    patterns = [
        ("anger", 0.72, [" angry ", " hate ", " furious ", " awful ", " terrible ", " worst ", " scam "]),
        ("sadness", 0.70, [" sad ", " disappointed ", " sorry ", " hurt ", " lonely ", " crying ", " broken "]),
        ("fear", 0.70, [" scared ", " afraid ", " worried ", " anxious ", " panic ", " nervous "]),
        ("joy", 0.72, [" happy ", " great ", " awesome ", " amazing ", " love it ", " excellent ", " perfect "]),
        ("love", 0.72, [" love ", " adore ", " beloved ", " favorite ", " thankful "]),
        ("surprise", 0.68, [" wow ", " surprised ", " shocking ", " unexpected ", " can't believe "]),
        ("disgust", 0.68, [" disgusting ", " gross ", " nasty ", " sick of "]),
        ("optimism", 0.66, [" hope ", " hopeful ", " will improve ", " looking forward "]),
    ]
    for label, confidence, terms in patterns:
        if any(term in lower for term in terms):
            return label, confidence
    return "neutral", 0.55


def safe_float(value: object, default: float) -> float:
    try:
        return float(value)
    except Exception:
        return default


def load_silver_csv(
    path: Path,
    source_name: str,
    limit: int,
    keep_threshold: float,
    review_threshold: float,
) -> tuple[list[dict], list[dict]]:
    if not path.exists():
        return [], []
    with path.open(newline="", encoding="utf-8", errors="replace") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        text_col = next((name for name in ("text", "cleaned_text", "comment", "review", "content") if name in columns), None)
        label_col = next((name for name in ("label_name", "emotion", "label") if name in columns), None)
        confidence_col = next((name for name in ("confidence", "score", "teacher_score") if name in columns), None)
        if text_col is None:
            raise SystemExit(f"Silver CSV needs a text/comment column: {path}")
        kept_rows: list[dict] = []
        review_rows: list[dict] = []
        for idx, source_row in enumerate(reader):
            if len(kept_rows) + len(review_rows) >= limit:
                break
            text = clean_text(source_row.get(text_col, ""))
            if not text:
                continue
            if label_col and source_row.get(label_col, "").strip() in LABEL_TO_ID:
                label = source_row[label_col].strip()
                confidence = safe_float(source_row.get(confidence_col, 0.80) or 0.80, 0.80)
                method = "teacher_model_label"
            else:
                label, confidence = lexical_weak_label(text)
                method = "lexical_weak_label"
            target_rows: list[dict]
            label_tier = "silver"
            final_decision = "keep"
            if confidence >= keep_threshold:
                target_rows = kept_rows
            elif confidence >= review_threshold:
                target_rows = review_rows
                label_tier = "review"
                final_decision = "review"
            else:
                continue
            target_rows.append(
                row(
                    prefix="silver",
                    source_platform=source_row.get("source_platform", "external"),
                    source_dataset=source_name,
                    source_split=split_for_id(f"{source_name}-{idx}-{text}"),
                    source_url=str(path),
                    source_record_id=str(source_row.get("id", idx)),
                    text=text,
                    fine_emotions=label,
                    label_name=label,
                    confidence=confidence,
                    label_tier=label_tier,
                    annotation_method=method,
                    final_decision=final_decision,
                    license_note="Silver row: verify source license and teacher-label policy before publication.",
                )
            )
        return kept_rows, review_rows


def load_sentiment140_silver(
    raw_dir: Path,
    force: bool,
    limit: int,
    keep_threshold: float,
    review_threshold: float,
) -> tuple[list[dict], list[dict]]:
    """Optional weak-label silver source used only when explicitly enabled."""
    if limit <= 0:
        return [], []
    import zipfile

    zip_path = raw_dir / "sentiment140" / "trainingandtestdata.zip"
    try:
        download(SENTIMENT140_URL, zip_path, force)
    except Exception:
        return [], []
    kept_rows: list[dict] = []
    review_rows: list[dict] = []
    # Sentiment140 training data is sorted by sentiment and normally contains 0/4.
    # Cap each source label so silver data does not become all-negative.
    per_source_label_limit = max(1, limit // 2)
    kept_by_source_label: Counter[str] = Counter()
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open("training.1600000.processed.noemoticon.csv") as raw:
            text_reader = csv.reader((line.decode("latin-1", errors="replace") for line in raw))
            for idx, parts in enumerate(text_reader):
                if len(kept_rows) + len(review_rows) >= limit:
                    break
                if len(parts) < 6 or parts[0] not in SENTIMENT_TO_EMOTION:
                    continue
                if kept_by_source_label[parts[0]] >= per_source_label_limit:
                    continue
                label, confidence = SENTIMENT_TO_EMOTION[parts[0]]
                text = clean_text(parts[5])
                if not text:
                    continue
                kept_by_source_label[parts[0]] += 1
                target_rows = kept_rows
                label_tier = "silver"
                final_decision = "keep"
                if confidence < keep_threshold and confidence >= review_threshold:
                    target_rows = review_rows
                    label_tier = "review"
                    final_decision = "review"
                elif confidence < review_threshold:
                    continue
                target_rows.append(
                    row(
                        prefix="s140",
                        source_platform="twitter",
                        source_dataset="Sentiment140 weak emotion mapping",
                        source_split=split_for_id(f"s140-{idx}-{text}"),
                        source_url=SENTIMENT140_URL,
                        source_record_id=str(idx),
                        text=text,
                        fine_emotions=label,
                        label_name=label,
                        confidence=confidence,
                        label_tier=label_tier,
                        annotation_method="weak_sentiment_to_emotion_mapping",
                        final_decision=final_decision,
                        license_note="Silver weak-label source; do not present as human emotion annotation.",
                    )
                )
    return kept_rows, review_rows


def dedupe(rows: list[dict]) -> tuple[list[dict], int]:
    seen: set[str] = set()
    output: list[dict] = []
    duplicates = 0
    for item in rows:
        key = item["cleaned_text"].lower()
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        output.append(item)
    return output, duplicates


def cap_total(rows: list[dict], target_rows: int) -> list[dict]:
    if target_rows <= 0 or len(rows) <= target_rows:
        return rows
    gold = [item for item in rows if item["label_tier"] == "gold"]
    silver = [item for item in rows if item["label_tier"] != "gold"]
    if len(gold) >= target_rows:
        return sorted(gold, key=lambda item: item["id"])[:target_rows]
    remaining = target_rows - len(gold)
    return gold + sorted(silver, key=lambda item: item["id"])[:remaining]


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_report(
    path: Path,
    final_rows: list[dict],
    review_rows: list[dict],
    duplicate_count: int,
    output_paths: dict[str, Path],
    *,
    target_rows: int,
    keep_threshold: float,
    review_threshold: float,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    all_rows = final_rows + review_rows
    by_source = Counter(item["source_platform"] for item in final_rows)
    by_dataset = Counter(item["source_dataset"] for item in final_rows)
    by_label = Counter(item["label_name"] for item in final_rows)
    by_split = Counter(item["source_split"] for item in final_rows)
    by_tier = Counter(item["label_tier"] for item in all_rows)
    review_by_label = Counter(item["label_name"] for item in review_rows)

    manifest = {
        "final_rows": len(final_rows),
        "review_rows": len(review_rows),
        "total_rows": len(all_rows),
        "target_rows": target_rows,
        "duplicate_rows_removed": duplicate_count,
        "keep_threshold": keep_threshold,
        "review_threshold": review_threshold,
        "counts_by_source": dict(sorted(by_source.items())),
        "counts_by_dataset": dict(sorted(by_dataset.items())),
        "counts_by_label": dict(sorted(by_label.items())),
        "counts_by_split": dict(sorted(by_split.items())),
        "counts_by_tier": dict(sorted(by_tier.items())),
        "review_counts_by_label": dict(sorted(review_by_label.items())),
        "outputs": {key: str(value) for key, value in output_paths.items()},
    }

    json_path = path.with_suffix(".json")
    json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    with path.open("w", encoding="utf-8") as handle:
        handle.write("# English Emotion Hybrid Dataset Report\n\n")
        handle.write(f"- Final training rows: `{len(final_rows)}`\n")
        handle.write(f"- Review queue rows: `{len(review_rows)}`\n")
        handle.write(f"- Total generated rows: `{len(all_rows)}`\n")
        handle.write(f"- Duplicate rows removed: `{duplicate_count}`\n")
        handle.write(f"- Silver keep threshold: `{keep_threshold}`\n")
        handle.write(f"- Review queue threshold: `{review_threshold}`\n")
        handle.write("- Label space: `anger`, `disgust`, `fear`, `joy`, `love`, `neutral`, `optimism`, `sadness`, `surprise`\n")
        handle.write("- Active direction: English Emotion NLP MLOps with RoBERTa\n\n")

        handle.write("## Output files\n\n")
        for name, output_path in output_paths.items():
            handle.write(f"- {name}: `{output_path}`\n")
        handle.write(f"- manifest_json: `{json_path}`\n")

        for title, counts in (
            ("Counts by label tier", by_tier),
            ("Final counts by split", by_split),
            ("Final counts by emotion", by_label),
            ("Final counts by source platform", by_source),
            ("Final counts by source dataset", by_dataset),
            ("Review queue by emotion", review_by_label),
        ):
            handle.write(f"\n## {title}\n\n")
            handle.write("| Name | Rows |\n|---|---:|\n")
            for name, count in sorted(counts.items()):
                handle.write(f"| `{name}` | {count} |\n")

        handle.write("\n## Notes\n\n")
        handle.write("- `gold` rows come from public human-labeled datasets.\n")
        handle.write("- `silver` rows are weak/teacher-labeled and should be described separately in papers.\n")
        handle.write("- `review` rows are low-confidence teacher outputs queued for manual inspection.\n")
        handle.write("- Large model binaries should stay in MLflow/MinIO, not Git.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", default="data/raw/english_emotion_sources")
    parser.add_argument("--processed", default="data/processed/english_emotion_150k.csv")
    parser.add_argument("--annotation", default="", help="Optional full labeled export; empty skips duplicate dataset output in annotations/.")
    parser.add_argument("--model-dataset", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--review-queue", default="annotations/english_emotion_review_queue.csv")
    parser.add_argument("--report", default="docs/reports/english_emotion_dataset_report.md")
    parser.add_argument("--target-rows", type=int, default=150000)
    parser.add_argument("--silver-csv", default="", help="Optional external CSV of English comments or teacher-labeled rows.")
    parser.add_argument("--silver-source-name", default="external_silver_comments")
    parser.add_argument("--silver-limit", type=int, default=45000)
    parser.add_argument("--silver-min-confidence", type=float, default=0.75)
    parser.add_argument("--review-min-confidence", type=float, default=0.45)
    parser.add_argument("--include-sentiment140-silver", action="store_true")
    parser.add_argument("--force-download", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    raw_dir = Path(args.raw_dir)

    rows: list[dict] = []
    rows.extend(load_tweeteval(raw_dir, args.force_download))
    rows.extend(load_goemotions(raw_dir, args.force_download))
    rows.extend(load_dair_emotion(raw_dir, args.force_download))

    final_row_count = sum(1 for item in rows if item["label_tier"] != "review")
    silver_needed = max(0, args.target_rows - final_row_count)
    if args.silver_csv:
        kept_rows, review_rows = load_silver_csv(
            Path(args.silver_csv),
            args.silver_source_name,
            min(args.silver_limit, silver_needed or args.silver_limit),
            args.silver_min_confidence,
            args.review_min_confidence,
        )
        rows.extend(kept_rows)
        rows.extend(review_rows)
    final_row_count = sum(1 for item in rows if item["label_tier"] != "review")
    silver_needed = max(0, args.target_rows - final_row_count)
    if args.include_sentiment140_silver and silver_needed > 0:
        # Pull a little more than the pre-dedupe gap; social data often contains duplicates.
        kept_rows, review_rows = load_sentiment140_silver(
            raw_dir,
            args.force_download,
            args.silver_limit,
            args.silver_min_confidence,
            args.review_min_confidence,
        )
        rows.extend(kept_rows)
        rows.extend(review_rows)

    rows.sort(key=lambda item: (TIER_PRIORITY.get(item["label_tier"], 99), item["source_split"], item["id"]))
    rows, duplicates = dedupe(rows)
    review_rows = [item for item in rows if item["label_tier"] == "review"]
    final_rows = [item for item in rows if item["label_tier"] != "review"]
    final_rows = cap_total(sorted(final_rows, key=lambda item: (item["label_tier"], item["source_split"], item["id"])), args.target_rows)

    processed_path = Path(args.processed)
    annotation_path = Path(args.annotation) if args.annotation else None
    model_dataset_path = Path(args.model_dataset)
    review_queue_path = Path(args.review_queue)
    report_path = Path(args.report)

    write_csv(processed_path, final_rows, FIELDNAMES)
    write_csv(model_dataset_path, final_rows, MODEL_FIELDNAMES)
    write_csv(review_queue_path, review_rows, FIELDNAMES)
    if annotation_path is not None:
        write_csv(annotation_path, final_rows, FIELDNAMES)

    dataset_manifest = {
        "dataset_path": str(processed_path),
        "dataset_sha256": file_sha256(processed_path),
        "rows": len(final_rows),
        "final_rows": len(final_rows),
        "review_rows": len(review_rows),
        "all_rows": len(final_rows) + len(review_rows),
        "target_rows": args.target_rows,
        "silver_keep_confidence_threshold": args.silver_min_confidence,
        "review_queue_confidence_threshold": args.review_min_confidence,
        "label_to_id": LABEL_TO_ID,
        "review_queue_path": str(review_queue_path),
    }
    manifest_path = processed_path.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(dataset_manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    write_report(
        report_path,
        final_rows,
        review_rows,
        duplicates,
        {
            "processed_dataset": processed_path,
            "model_dataset": model_dataset_path,
            "review_queue": review_queue_path,
            "dataset_manifest": manifest_path,
            **({"annotation_dataset": annotation_path} if annotation_path is not None else {}),
        },
        target_rows=args.target_rows,
        keep_threshold=args.silver_min_confidence,
        review_threshold=args.review_min_confidence,
    )

    gap = max(0, args.target_rows - len(final_rows))
    print(f"Wrote {len(final_rows)} training rows and {len(review_rows)} review-queue rows")
    if gap:
        print(f"Warning: dataset is {gap} rows below target. Add --silver-csv or --include-sentiment140-silver.")
    print(f"Processed: {processed_path}")
    print(f"Model dataset: {model_dataset_path}")
    print(f"Review queue: {review_queue_path}")
    if annotation_path is not None:
        print(f"Annotation: {annotation_path}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()
