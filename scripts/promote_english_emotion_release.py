#!/usr/bin/env python3
"""Promote an English emotion model run into deployment/current metadata.

This script does not copy large model binaries into Git. It writes deployment
metadata that points to MLflow/registry artifacts, and archives the previous
current snapshot into deployment/releases.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
from datetime import datetime, timezone
from pathlib import Path


def now_id() -> str:
    return datetime.now(timezone.utc).strftime("english_emotion__%Y%m%d_%H%M%S")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def has_files(path: Path) -> bool:
    return path.exists() and any(path.iterdir())


def archive_current(current_dir: Path, releases_dir: Path, release_id: str) -> Path | None:
    if not has_files(current_dir):
        return None
    archive_dir = releases_dir / release_id
    archive_dir.parent.mkdir(parents=True, exist_ok=True)
    if archive_dir.exists():
        shutil.rmtree(archive_dir)
    shutil.copytree(current_dir, archive_dir)
    shutil.rmtree(current_dir)
    return archive_dir


def gate(
    metrics: dict,
    macro_threshold: float,
    accuracy_threshold: float,
    micro_threshold: float,
    min_class_f1_threshold: float,
) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    macro_f1 = float(metrics.get("macro_f1", 0.0))
    if macro_f1 < macro_threshold:
        reasons.append(f"macro_f1 {macro_f1:.4f} < {macro_threshold:.4f}")
    accuracy = float(metrics.get("accuracy", 0.0))
    if accuracy < accuracy_threshold:
        reasons.append(f"accuracy {accuracy:.4f} < {accuracy_threshold:.4f}")
    micro_f1 = float(metrics.get("micro_f1", accuracy))
    if micro_f1 < micro_threshold:
        reasons.append(f"micro_f1 {micro_f1:.4f} < {micro_threshold:.4f}")
    val_loss = metrics.get("eval_loss", metrics.get("validation_loss"))
    if val_loss is not None and not math.isfinite(float(val_loss)):
        reasons.append("validation loss is not finite")

    per_class = metrics.get("per_class_f1", {})
    if per_class:
        low = {label: score for label, score in per_class.items() if float(score) < min_class_f1_threshold}
        if low:
            reasons.append(f"per-class F1 below threshold: {low}")
    return not reasons, reasons


def write_current(
    current_dir: Path,
    *,
    release_id: str,
    metrics: dict,
    dataset_manifest: dict,
    model_uri: str,
    model_name: str,
    model_version: str,
    requested_by: str,
    source_sha: str,
    artifact_paths: dict | None = None,
) -> None:
    current_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "release_id": release_id,
        "generated_at": generated_at,
        "active_direction": "english-emotion-nlp-mlops",
        "model_name": model_name,
        "model_version": model_version,
        "model_uri": model_uri,
        "requested_by": requested_by,
        "source_sha": source_sha,
        "metrics": metrics,
        "dataset": dataset_manifest,
        "artifact_paths": artifact_paths or {},
    }
    (current_dir / "release.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    (current_dir / "label_map.json").write_text(
        json.dumps(dataset_manifest.get("label_to_id", {}), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (current_dir / "DEPLOYMENT_ARTIFACTS.md").write_text(
        "\n".join(
            [
                "# Current English Emotion Deployment",
                "",
                f"- Release ID: `{release_id}`",
                f"- Generated at: `{generated_at}`",
                f"- Model name: `{model_name}`",
                f"- Model version: `{model_version}`",
                f"- Model URI: `{model_uri}`",
                f"- Dataset path: `{dataset_manifest.get('dataset_path', '')}`",
                f"- Dataset sha256: `{dataset_manifest.get('dataset_sha256', '')}`",
                f"- Dataset rows: `{dataset_manifest.get('rows', '')}`",
                f"- Dataset snapshot: `{(artifact_paths or {}).get('dataset_snapshot', '')}`",
                f"- Model artifact: `{(artifact_paths or {}).get('model_artifact', '')}`",
                f"- Report: `{(artifact_paths or {}).get('report', '')}`",
                f"- Macro-F1: `{metrics.get('macro_f1', '')}`",
                f"- Weighted-F1: `{metrics.get('weighted_f1', '')}`",
                "",
                "## Notes",
                "",
                "- Large model binaries should normally live in MLflow/MinIO.",
                "- Local `artifacts/` snapshots are ignored by Git and are useful for offline/local deployment.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", required=True, help="Training metrics JSON from the trainer.")
    parser.add_argument("--dataset-manifest", required=True, help="Dataset manifest JSON.")
    parser.add_argument("--model-uri", default="", help="MLflow model URI. Defaults to metrics.model_uri.")
    parser.add_argument("--model-name", default="english-emotion-roberta")
    parser.add_argument("--model-version", default="")
    parser.add_argument("--release-id", default="", help="Release id to write into current. Defaults to a new timestamp id.")
    parser.add_argument("--artifact-paths-json", default="", help="Optional JSON map with model/dataset/report artifact paths.")
    parser.add_argument("--requested-by", default="ci")
    parser.add_argument("--source-sha", default="")
    parser.add_argument("--current-dir", default="deployment/current")
    parser.add_argument("--releases-dir", default="deployment/releases")
    parser.add_argument("--macro-f1-threshold", type=float, default=0.65)
    parser.add_argument("--accuracy-threshold", type=float, default=0.80)
    parser.add_argument("--micro-f1-threshold", type=float, default=0.80)
    parser.add_argument("--min-class-f1-threshold", type=float, default=0.30)
    parser.add_argument("--allow-failed-gate", action="store_true", help="Write metadata even when gate fails.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metrics = read_json(Path(args.metrics))
    dataset_manifest = read_json(Path(args.dataset_manifest))
    ok, reasons = gate(
        metrics,
        args.macro_f1_threshold,
        args.accuracy_threshold,
        args.micro_f1_threshold,
        args.min_class_f1_threshold,
    )
    if not ok and not args.allow_failed_gate:
        raise SystemExit("Promotion gate failed: " + "; ".join(reasons))

    release_id = args.release_id or now_id()
    current_dir = Path(args.current_dir)
    releases_dir = Path(args.releases_dir)
    archived = archive_current(current_dir, releases_dir, release_id)
    write_current(
        current_dir,
        release_id=release_id,
        metrics=metrics,
        dataset_manifest=dataset_manifest,
        model_uri=args.model_uri or metrics.get("model_uri", ""),
        model_name=args.model_name,
        model_version=args.model_version or str(metrics.get("model_version", "")),
        requested_by=args.requested_by,
        source_sha=args.source_sha,
        artifact_paths=read_json(Path(args.artifact_paths_json)) if args.artifact_paths_json else {},
    )
    status_path = current_dir / "promotion_status.json"
    status_path.write_text(
        json.dumps({"passed": ok, "reasons": reasons, "archived_previous": str(archived or "")}, indent=2),
        encoding="utf-8",
    )
    print(f"Promoted release: {release_id}")
    print(f"Current dir: {current_dir}")
    if archived:
        print(f"Archived previous current: {archived}")


if __name__ == "__main__":
    main()
