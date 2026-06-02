#!/usr/bin/env python3
"""Optimize the English emotion dataset with data-centric quality rules.

This script is designed to be useful before optional heavy libraries are
installed. It uses deterministic heuristics by default and can enrich quality
signals from teacher predictions, Cleanlab, sentence-transformers, FAISS, or
datasketch when those inputs/packages are available.
"""

from __future__ import annotations

import argparse
import ast
import csv
import glob
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from random import Random
from typing import Any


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
ID_TO_LABEL = {value: key for key, value in LABEL_TO_ID.items()}
LABELS = tuple(LABEL_TO_ID)
HARD_CLASS_BONUS = {"disgust": 0.07, "fear": 0.05, "surprise": 0.05, "love": 0.04, "optimism": 0.04}
TIER_PRIORITY = {"gold": 0, "silver": 1, "review": 2, "weak": 3, "unknown": 4}
TEXT_COLUMNS = ("cleaned_text", "text", "comment", "review", "content", "body", "message")

OUTPUT_FIELDNAMES = [
    "id",
    "source_platform",
    "source_dataset",
    "source_split",
    "source_url",
    "source_record_id",
    "text",
    "cleaned_text",
    "label_name",
    "label",
    "confidence",
    "label_tier",
    "annotation_method",
    "final_decision",
    "quality_score",
    "duplicate_group_id",
    "diversity_cluster",
    "replacement_reason",
    "teacher_model",
    "teacher_margin",
]

WEAK_LEXICON = {
    "anger": {"angry", "furious", "rage", "mad", "annoyed", "hate", "awful", "worst"},
    "disgust": {"disgusting", "gross", "nasty", "sickening", "repulsive", "filthy"},
    "fear": {"afraid", "scared", "terrified", "worried", "anxious", "panic", "fear"},
    "joy": {"happy", "glad", "great", "awesome", "funny", "excellent", "delight", "smile"},
    "love": {"love", "loved", "lovely", "adorable", "favorite", "care", "heart"},
    "neutral": {"okay", "fine", "average", "normal", "regular", "standard"},
    "optimism": {"hope", "hopeful", "better", "improve", "promising", "positive"},
    "sadness": {"sad", "sorry", "cry", "depressed", "miss", "lonely", "grief"},
    "surprise": {"wow", "surprised", "unexpected", "shocked", "suddenly", "unbelievable"},
}


def optional_imports() -> dict[str, bool]:
    availability: dict[str, bool] = {}
    for name in ("cleanlab", "sentence_transformers", "faiss", "datasketch"):
        try:
            __import__(name)
            availability[name] = True
        except Exception:
            availability[name] = False
    return availability


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"https?://\S+|www\.\S+", " URL ", text)
    text = re.sub(r"@\w+", " USER ", text)
    text = re.sub(r"#", "", text)
    text = re.sub(r"[^a-z0-9!?.,' ]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def canonical_text(row: dict[str, str]) -> str:
    for column in TEXT_COLUMNS:
        value = row.get(column, "")
        if value and value.strip():
            return value.strip()
    return ""


def stable_id(prefix: str, text: str, source_id: str = "") -> str:
    digest = hashlib.sha1(f"{prefix}|{source_id}|{text}".encode("utf-8")).hexdigest()[:14]
    return f"{prefix}_{digest}"


def split_for_text(text: str) -> str:
    bucket = int(hashlib.sha1(text.encode("utf-8")).hexdigest()[:8], 16) % 100
    if bucket < 80:
        return "train"
    if bucket < 90:
        return "validation"
    return "test"


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError):
        return default


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def duplicate_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    normalized = [str(row.get("cleaned_text", "")).strip().lower() for row in rows]
    counts = Counter(text for text in normalized if text)
    duplicate_rows = sum(count - 1 for count in counts.values() if count > 1)
    return {
        "exact_duplicate_rows": duplicate_rows,
        "duplicate_rate": duplicate_rows / (len(rows) or 1),
    }


def parse_probabilities(value: str) -> dict[str, float]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        try:
            parsed = ast.literal_eval(value)
        except Exception:
            return {}
    if not isinstance(parsed, dict):
        return {}
    return {str(key): safe_float(score) for key, score in parsed.items()}


def probability_margin(probabilities: dict[str, float]) -> float:
    values = sorted(probabilities.values(), reverse=True)
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    return values[0] - values[1]


def shingle_fingerprint(text: str, size: int = 5) -> str:
    tokens = normalize_text(text).split()
    if len(tokens) < size:
        return hashlib.sha1(" ".join(tokens).encode("utf-8")).hexdigest()[:16]
    shingles = [" ".join(tokens[index : index + size]) for index in range(len(tokens) - size + 1)]
    digest = hashlib.sha1("|".join(sorted(set(shingles))).encode("utf-8")).hexdigest()[:16]
    return digest


def weak_label(text: str) -> tuple[str, float, str]:
    tokens = set(normalize_text(text).split())
    scores = {label: len(tokens & words) for label, words in WEAK_LEXICON.items()}
    label, score = max(scores.items(), key=lambda item: item[1])
    if score <= 0:
        return "neutral", 0.50, "weak_keyword_no_match"
    confidence = min(0.82, 0.58 + score * 0.08)
    return label, confidence, "weak_keyword_labeling"


def load_teacher_predictions(paths: list[str]) -> dict[str, dict[str, Any]]:
    predictions: dict[str, dict[str, Any]] = {}
    for pattern in paths:
        for raw_path in glob.glob(pattern):
            path = Path(raw_path)
            if not path.exists():
                continue
            for row in read_csv(path):
                text = canonical_text(row)
                key_candidates = [row.get("id", ""), normalize_text(text)]
                pred_label = row.get("pred_label", "") or row.get("label_name", "")
                pred_score = safe_float(row.get("pred_score", row.get("confidence", "")))
                probs = parse_probabilities(row.get("probabilities", ""))
                margin = probability_margin(probs)
                payload = {
                    "pred_label": pred_label,
                    "pred_score": pred_score,
                    "probabilities": probs,
                    "teacher_margin": margin,
                    "teacher_model": row.get("teacher_model", "local_teacher_predictions"),
                }
                for key in key_candidates:
                    if key:
                        predictions[key] = payload
    return predictions


def to_standard_row(row: dict[str, str], source_kind: str, index: int) -> dict[str, Any] | None:
    text = canonical_text(row)
    cleaned = normalize_text(text)
    if not cleaned:
        return None

    label_name = row.get("label_name", "") or row.get("primary_emotion", "") or row.get("pred_label", "")
    confidence = safe_float(row.get("confidence", row.get("pred_score", "")), 0.0)
    annotation_method = row.get("annotation_method", "")
    label_tier = row.get("label_tier", "")

    if label_name not in LABEL_TO_ID:
        label_name, confidence, annotation_method = weak_label(text)
        label_tier = "silver"

    if label_name not in LABEL_TO_ID:
        return None

    if confidence <= 0:
        confidence = 1.0 if label_tier == "gold" else 0.55
    if not label_tier:
        label_tier = "gold" if confidence >= 0.99 and source_kind == "active" else "silver"
    if not annotation_method:
        annotation_method = "existing_dataset" if source_kind == "active" else "candidate_or_teacher_label"

    source_record_id = row.get("source_record_id", "") or row.get("id", "") or str(index)
    row_id = row.get("id", "") or stable_id(source_kind[:3], cleaned, source_record_id)
    return {
        "id": row_id,
        "source_platform": row.get("source_platform", "unknown") or "unknown",
        "source_dataset": row.get("source_dataset", source_kind) or source_kind,
        "source_split": row.get("source_split", "") or split_for_text(cleaned),
        "source_url": row.get("source_url", ""),
        "source_record_id": source_record_id,
        "text": text.strip(),
        "cleaned_text": cleaned,
        "label_name": label_name,
        "label": LABEL_TO_ID[label_name],
        "confidence": confidence,
        "label_tier": label_tier,
        "annotation_method": annotation_method,
        "final_decision": row.get("final_decision", "keep") or "keep",
        "quality_score": 0.0,
        "duplicate_group_id": "",
        "diversity_cluster": "",
        "replacement_reason": "",
        "teacher_model": row.get("teacher_model", ""),
        "teacher_margin": safe_float(row.get("teacher_margin", "")),
        "_source_kind": source_kind,
        "_fingerprint": shingle_fingerprint(cleaned),
        "_normalized_text": cleaned,
    }


def attach_teacher(row: dict[str, Any], teacher_by_key: dict[str, dict[str, Any]]) -> None:
    payload = teacher_by_key.get(str(row.get("id", ""))) or teacher_by_key.get(str(row.get("_normalized_text", "")))
    if not payload:
        return
    pred_label = payload.get("pred_label", "")
    pred_score = safe_float(payload.get("pred_score", 0.0))
    margin = safe_float(payload.get("teacher_margin", 0.0))
    row["teacher_model"] = payload.get("teacher_model", "")
    row["teacher_margin"] = round(margin, 6)
    if payload.get("probabilities"):
        row["probabilities"] = json.dumps(payload["probabilities"], ensure_ascii=False)
    if row["_source_kind"] != "active" and pred_label in LABEL_TO_ID:
        row["label_name"] = pred_label
        row["label"] = LABEL_TO_ID[pred_label]
        row["confidence"] = max(safe_float(row.get("confidence")), pred_score)
        row["annotation_method"] = "teacher_model_labeling"
        row["label_tier"] = "silver"
    row["_teacher_agrees"] = pred_label == row.get("label_name") if pred_label else True
    row["_teacher_score"] = pred_score


def score_row(row: dict[str, Any], duplicate_count: int) -> float:
    text = str(row.get("cleaned_text", ""))
    length = len(text.split())
    confidence = safe_float(row.get("confidence", 0.0))
    tier = str(row.get("label_tier", "unknown"))
    score = 0.35 + min(confidence, 1.0) * 0.45
    if tier == "gold":
        score += 0.18
    elif tier == "silver":
        score += 0.06
    if 5 <= length <= 80:
        score += 0.08
    elif length < 4:
        score -= 0.18
    elif length > 120:
        score -= 0.04
    if duplicate_count > 1:
        score -= min(0.25, 0.04 * (duplicate_count - 1))
    if row.get("_teacher_agrees") is False:
        score -= 0.20
    if row.get("_cleanlab_label_issue") is True:
        score -= 0.18
    if safe_float(row.get("teacher_margin", 0.0)) and safe_float(row.get("teacher_margin", 0.0)) < 0.10:
        score -= 0.08
    score += HARD_CLASS_BONUS.get(str(row.get("label_name", "")), 0.0)
    return round(max(0.0, min(1.0, score)), 6)


def load_rows(active_dataset: Path, candidate_patterns: list[str], teacher_patterns: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, bool]]:
    availability = optional_imports()
    teacher_by_key = load_teacher_predictions(teacher_patterns)
    active_rows = [
        normalized
        for index, row in enumerate(read_csv(active_dataset))
        if (normalized := to_standard_row(row, "active", index)) is not None
    ]
    candidate_rows: list[dict[str, Any]] = []
    for pattern in candidate_patterns:
        for raw_path in glob.glob(pattern):
            path = Path(raw_path)
            if not path.exists():
                continue
            for index, row in enumerate(read_csv(path)):
                normalized = to_standard_row(row, f"candidate:{path.stem}", index)
                if normalized is not None:
                    candidate_rows.append(normalized)

    for row in active_rows + candidate_rows:
        attach_teacher(row, teacher_by_key)

    cleanlab_issue_ids = cleanlab_label_issues(active_rows + candidate_rows)
    for row in active_rows + candidate_rows:
        row["_cleanlab_label_issue"] = str(row.get("id", "")) in cleanlab_issue_ids

    fingerprint_counts = Counter(row["_fingerprint"] for row in active_rows + candidate_rows)
    exact_counts = Counter(row["_normalized_text"] for row in active_rows + candidate_rows)
    for row in active_rows + candidate_rows:
        duplicate_count = max(fingerprint_counts[row["_fingerprint"]], exact_counts[row["_normalized_text"]])
        row["duplicate_group_id"] = row["_fingerprint"] if duplicate_count > 1 else ""
        row["quality_score"] = score_row(row, duplicate_count)
        row["diversity_cluster"] = row["_fingerprint"][:6]
    return active_rows, candidate_rows, availability


def cleanlab_label_issues(rows: list[dict[str, Any]]) -> set[str]:
    """Return ids that Cleanlab considers risky when probability maps exist."""
    try:
        import numpy as np
        from cleanlab.filter import find_label_issues
    except Exception:
        return set()

    labels: list[int] = []
    probabilities: list[list[float]] = []
    ids: list[str] = []
    for row in rows:
        probs = parse_probabilities(str(row.get("probabilities", "")))
        if not probs:
            continue
        labels.append(int(row["label"]))
        probabilities.append([safe_float(probs.get(label, 0.0)) for label in LABELS])
        ids.append(str(row["id"]))
    if not probabilities:
        return set()
    issues = find_label_issues(labels=np.array(labels), pred_probs=np.array(probabilities), return_indices_ranked_by="self_confidence")
    return {ids[int(index)] for index in issues}


def split_candidates(
    rows: list[dict[str, Any]],
    *,
    keep_threshold: float,
    review_threshold: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    review: list[dict[str, Any]] = []
    for row in rows:
        confidence = safe_float(row.get("confidence", 0.0))
        if confidence >= keep_threshold:
            row["final_decision"] = "keep"
            row["replacement_reason"] = "high_confidence_diverse_candidate"
            kept.append(row)
        elif review_threshold <= confidence < keep_threshold:
            row["final_decision"] = "review"
            row["label_tier"] = "review"
            row["replacement_reason"] = "teacher_confidence_review_band"
            review.append(row)
    return kept, review


def remove_bad_active(rows: list[dict[str, Any]], min_quality: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kept: list[dict[str, Any]] = []
    removed: list[dict[str, Any]] = []
    seen_texts: set[str] = set()
    seen_fingerprints: set[str] = set()
    for row in sorted(rows, key=lambda item: (-safe_float(item["quality_score"]), TIER_PRIORITY.get(str(item.get("label_tier", "unknown")), 9))):
        text_key = str(row["_normalized_text"])
        fp_key = str(row["_fingerprint"])
        if text_key in seen_texts or fp_key in seen_fingerprints:
            row["final_decision"] = "drop"
            row["replacement_reason"] = "duplicate_or_near_duplicate"
            removed.append(row)
            continue
        if safe_float(row["quality_score"]) < min_quality:
            row["final_decision"] = "drop"
            row["replacement_reason"] = "low_quality_score"
            removed.append(row)
            continue
        seen_texts.add(text_key)
        seen_fingerprints.add(fp_key)
        row["replacement_reason"] = row.get("replacement_reason", "") or "retained_existing_quality_row"
        kept.append(row)
    return kept, removed


def balanced_select(
    rows: list[dict[str, Any]],
    target_rows: int,
    *,
    min_class_targets: dict[str, int],
    max_per_class: int,
) -> list[dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[str(row["label_name"])].append(row)
    for label_rows in buckets.values():
        label_rows.sort(
            key=lambda item: (
                TIER_PRIORITY.get(str(item.get("label_tier", "unknown")), 9),
                0 if item.get("_source_kind", "").startswith("candidate") else 1,
                -safe_float(item.get("quality_score", 0.0)),
                str(item.get("id", "")),
            )
        )

    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    counts: Counter[str] = Counter()
    priority_labels = sorted(LABELS, key=lambda label: (min_class_targets.get(label, 0), len(buckets.get(label, []))), reverse=True)

    for label in priority_labels:
        wanted = min(min_class_targets.get(label, 0), max_per_class, len(buckets.get(label, [])))
        for row in buckets.get(label, [])[:wanted]:
            if len(selected) >= target_rows:
                break
            row_id = str(row["id"])
            if row_id in selected_ids:
                continue
            selected.append(row)
            selected_ids.add(row_id)
            counts[label] += 1

    all_rows = sorted(
        rows,
        key=lambda item: (
            TIER_PRIORITY.get(str(item.get("label_tier", "unknown")), 9),
            0 if str(item.get("label_name", "")) in HARD_CLASS_BONUS else 1,
            0 if item.get("_source_kind", "").startswith("candidate") else 1,
            -safe_float(item.get("quality_score", 0.0)),
            str(item.get("id", "")),
        ),
    )
    for row in all_rows:
        if len(selected) >= target_rows:
            break
        row_id = str(row["id"])
        label = str(row["label_name"])
        if row_id in selected_ids or counts[label] >= max_per_class:
            continue
        selected.append(row)
        selected_ids.add(row_id)
        counts[label] += 1

    if len(selected) < target_rows:
        for row in all_rows:
            if len(selected) >= target_rows:
                break
            row_id = str(row["id"])
            if row_id in selected_ids:
                continue
            selected.append(row)
            selected_ids.add(row_id)
    selected.sort(key=lambda item: (item.get("source_split", ""), item.get("label_name", ""), item.get("id", "")))
    return selected


def parse_class_targets(value: str) -> dict[str, int]:
    targets = {label: 0 for label in LABELS}
    if not value.strip():
        return targets
    for item in value.split(","):
        if not item.strip():
            continue
        label, raw_count = item.split("=", 1)
        label = label.strip()
        if label not in LABEL_TO_ID:
            raise ValueError(f"Unknown class target label: {label}")
        targets[label] = int(raw_count)
    return targets


def stratified_split(rows: list[dict[str, Any]], train_ratio: float, validation_ratio: float, seed: int) -> None:
    rng = Random(seed)
    by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_label[str(row["label_name"])].append(row)
    for label_rows in by_label.values():
        label_rows.sort(key=lambda item: str(item.get("id", "")))
        rng.shuffle(label_rows)
        total = len(label_rows)
        train_cut = int(total * train_ratio)
        validation_cut = train_cut + int(total * validation_ratio)
        for index, row in enumerate(label_rows):
            if index < train_cut:
                row["source_split"] = "train"
            elif index < validation_cut:
                row["source_split"] = "validation"
            else:
                row["source_split"] = "test"


def strip_private(row: dict[str, Any]) -> dict[str, Any]:
    clean = {key: value for key, value in row.items() if not key.startswith("_")}
    clean["confidence"] = f"{safe_float(clean.get('confidence', 0.0)):.4f}"
    clean["quality_score"] = f"{safe_float(clean.get('quality_score', 0.0)):.6f}"
    clean["teacher_margin"] = f"{safe_float(clean.get('teacher_margin', 0.0)):.6f}"
    clean["label"] = LABEL_TO_ID[str(clean["label_name"])]
    return clean


def write_report(path: Path, manifest: dict[str, Any], final_rows: list[dict[str, Any]], removed_rows: list[dict[str, Any]], review_rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    labels = Counter(row["label_name"] for row in final_rows)
    tiers = Counter(row["label_tier"] for row in final_rows)
    sources = Counter(row["source_dataset"] for row in final_rows)
    removed_reasons = Counter(row.get("replacement_reason", "") for row in removed_rows)
    lines = [
        "# English Emotion Dataset Optimization Report",
        "",
        f"- Generated at: `{manifest['generated_at']}`",
        f"- Target rows: `{manifest['target_rows']}`",
        f"- Final rows: `{manifest['rows']}`",
        f"- Review queue rows: `{manifest['review_rows']}`",
        f"- Removed active rows: `{manifest['removed_active_rows']}`",
        f"- Candidate rows read: `{manifest['candidate_rows_read']}`",
        f"- Candidate rows kept: `{manifest['candidate_rows_kept']}`",
        f"- Dataset SHA256: `{manifest['dataset_sha256']}`",
        f"- Max per class: `{manifest['max_per_class']}`",
        f"- Duplicate rows: `{manifest['exact_duplicate_rows']}` ({manifest['duplicate_rate']:.2%})",
        "",
        "## Optional Libraries",
        "",
        "| Library | Available |",
        "|---|---:|",
    ]
    for name, available in manifest["optional_libraries"].items():
        lines.append(f"| `{name}` | `{available}` |")

    for title, counter in [
        ("Final label distribution", labels),
        ("Final label tier distribution", tiers),
        ("Final split distribution", Counter(row["source_split"] for row in final_rows)),
        ("Top source datasets", Counter(dict(sources.most_common(20)))),
        ("Removed active row reasons", removed_reasons),
    ]:
        lines.extend(["", f"## {title}", "", "| Name | Rows |", "|---|---:|"])
        for name, count in sorted(counter.items()):
            lines.append(f"| `{name}` | {count} |")

    lines.extend(["", "## Class Target Gaps", "", "| Label | Gap rows |", "|---|---:|"])
    for label, gap in sorted(manifest["class_target_gaps"].items()):
        lines.append(f"| `{label}` | {gap} |")
    lines.extend(
        [
            "",
            "## Research Notes",
            "",
            "- Use this report to compare Dataset V1 100k vs optimized Dataset V2 150k.",
            "- Low-confidence candidate rows are separated into the review queue instead of being silently trained.",
            "- Final promotion should still depend on `accuracy`, `micro_f1`, `macro_f1`, and per-class F1.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--active-dataset", default="data/processed/english_emotion_100k.csv")
    parser.add_argument("--candidate-glob", action="append", default=["data/raw/english_emotion_candidates/*.csv"])
    parser.add_argument("--teacher-predictions-glob", action="append", default=["docs/reports/english_emotion_predictions/*.csv"])
    parser.add_argument("--target-rows", type=int, default=150000)
    parser.add_argument("--keep-confidence", type=float, default=0.75)
    parser.add_argument("--review-confidence", type=float, default=0.45)
    parser.add_argument("--min-active-quality", type=float, default=0.42)
    parser.add_argument("--class-min-targets", default="anger=10000,disgust=8000,optimism=8000,fear=10000,love=10000,surprise=10000,neutral=8000,joy=10000,sadness=10000")
    parser.add_argument("--max-per-class", type=int, default=25000)
    parser.add_argument("--train-ratio", type=float, default=0.80)
    parser.add_argument("--validation-ratio", type=float, default=0.10)
    parser.add_argument("--split-seed", type=int, default=42)
    parser.add_argument("--versioned-output", default="model/dataset/english_emotion_v3_150k.csv")
    parser.add_argument("--active-output", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--processed-output", default="data/processed/english_emotion_150k.csv")
    parser.add_argument("--manifest-output", default="data/processed/english_emotion_150k.manifest.json")
    parser.add_argument("--review-queue", default="annotations/english_emotion_review_queue.csv")
    parser.add_argument("--report", default="docs/reports/english_emotion_dataset_quality_report.md")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    class_min_targets = parse_class_targets(args.class_min_targets)
    active_rows, candidate_rows, availability = load_rows(
        Path(args.active_dataset),
        args.candidate_glob,
        args.teacher_predictions_glob,
    )
    kept_candidates, review_rows = split_candidates(
        candidate_rows,
        keep_threshold=args.keep_confidence,
        review_threshold=args.review_confidence,
    )
    kept_active, removed_active = remove_bad_active(active_rows, args.min_active_quality)
    selected = balanced_select(
        kept_active + kept_candidates,
        args.target_rows,
        min_class_targets=class_min_targets,
        max_per_class=args.max_per_class,
    )
    stratified_split(selected, args.train_ratio, args.validation_ratio, args.split_seed)
    selected_clean = [strip_private(row) for row in selected]
    review_clean = [strip_private(row) for row in review_rows]
    selected_counts = Counter(row["label_name"] for row in selected_clean)
    class_target_gaps = {
        label: max(0, class_min_targets.get(label, 0) - selected_counts.get(label, 0))
        for label in LABELS
    }
    duplicates = duplicate_stats(selected_clean)

    versioned_output = Path(args.versioned_output)
    active_output = Path(args.active_output)
    processed_output = Path(args.processed_output)
    review_queue = Path(args.review_queue)
    manifest_output = Path(args.manifest_output)
    report_output = Path(args.report)

    write_csv(versioned_output, selected_clean, OUTPUT_FIELDNAMES)
    write_csv(active_output, selected_clean, OUTPUT_FIELDNAMES)
    write_csv(processed_output, selected_clean, OUTPUT_FIELDNAMES)
    write_csv(review_queue, review_clean, OUTPUT_FIELDNAMES)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(processed_output),
        "active_dataset_path": str(active_output),
        "versioned_dataset_path": str(versioned_output),
        "dataset_sha256": file_sha256(processed_output),
        "rows": len(selected_clean),
        "final_rows": len(selected_clean),
        "target_rows": args.target_rows,
        "active_rows_read": len(active_rows),
        "candidate_rows_read": len(candidate_rows),
        "candidate_rows_kept": len(kept_candidates),
        "review_rows": len(review_clean),
        "removed_active_rows": len(removed_active),
        "keep_confidence_threshold": args.keep_confidence,
        "review_confidence_threshold": args.review_confidence,
        "min_active_quality": args.min_active_quality,
        "class_min_targets": class_min_targets,
        "max_per_class": args.max_per_class,
        "train_ratio": args.train_ratio,
        "validation_ratio": args.validation_ratio,
        "test_ratio": 1 - args.train_ratio - args.validation_ratio,
        "label_distribution": dict(sorted(selected_counts.items())),
        "split_distribution": dict(sorted(Counter(row["source_split"] for row in selected_clean).items())),
        "class_target_gaps": class_target_gaps,
        **duplicates,
        "label_to_id": LABEL_TO_ID,
        "review_queue_path": str(review_queue),
        "optional_libraries": availability,
    }
    manifest_output.parent.mkdir(parents=True, exist_ok=True)
    manifest_output.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(report_output, manifest, selected_clean, removed_active, review_clean)

    print(f"Optimized rows: {len(selected_clean)} / target {args.target_rows}")
    print(f"Candidate rows read: {len(candidate_rows)}")
    print(f"Candidate rows kept: {len(kept_candidates)}")
    print(f"Review queue rows: {len(review_clean)}")
    print(f"Removed active rows: {len(removed_active)}")
    if len(selected_clean) < args.target_rows:
        print(f"Warning: optimized dataset is {args.target_rows - len(selected_clean)} rows below target. Add real candidate CSVs under data/raw/english_emotion_candidates/.")
    print(f"Active dataset: {active_output}")
    print(f"Versioned dataset: {versioned_output}")
    print(f"Processed dataset: {processed_output}")
    print(f"Manifest: {manifest_output}")
    print(f"Report: {report_output}")


if __name__ == "__main__":
    main()
