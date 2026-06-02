#!/usr/bin/env python3
"""Compare a trained English emotion run with current and archive/promote it.

Behavior:
- always archive the evaluated run into deployment/releases/
- if the run is better than the current production snapshot and passes the gate,
  promote it into deployment/current/
- otherwise keep current untouched and leave the new run only in releases
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_dataset_manifest(path: Path, metrics: dict[str, Any], dataset_path: Path) -> None:
    if path.exists():
        return
    rows = int(metrics.get("train_size", 0) or 0) + int(metrics.get("eval_size", 0) or 0)
    manifest = {
        "dataset_path": str(dataset_path),
        "dataset_sha256": sha256_file(dataset_path) if dataset_path.is_file() else metrics.get("dataset_sha256", ""),
        "rows": rows,
        "final_rows": rows,
        "review_rows": 0,
        "target_rows": rows,
        "label_to_id": {
            "anger": 0,
            "disgust": 1,
            "fear": 2,
            "joy": 3,
            "love": 4,
            "neutral": 5,
            "optimism": 6,
            "sadness": 7,
            "surprise": 8,
        },
        "generated_from": "finalize_metrics_fallback",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Warning: dataset manifest not found, generated fallback manifest: {path}")


def metric_tuple(metrics: dict[str, Any]) -> tuple[float, float, float]:
    macro_f1 = float(metrics.get("macro_f1", 0.0))
    micro_f1 = float(metrics.get("micro_f1", metrics.get("accuracy", 0.0)))
    accuracy = float(metrics.get("accuracy", 0.0))
    return (round(macro_f1, 4), round(micro_f1, 4), round(accuracy, 4))


def is_better_than_current(new_metrics: dict[str, Any], current_metrics: dict[str, Any] | None) -> bool:
    if not current_metrics:
        return True
    return metric_tuple(new_metrics) > metric_tuple(current_metrics)


def gate_reasons(
    metrics: dict[str, Any],
    *,
    macro_f1_threshold: float,
    accuracy_threshold: float,
    micro_f1_threshold: float,
    min_class_f1_threshold: float,
) -> list[str]:
    reasons: list[str] = []
    macro_f1 = float(metrics.get("macro_f1", 0.0))
    accuracy = float(metrics.get("accuracy", 0.0))
    micro_f1 = float(metrics.get("micro_f1", accuracy))
    if macro_f1 < macro_f1_threshold:
        reasons.append(f"macro_f1 {macro_f1:.4f} < {macro_f1_threshold:.4f}")
    if accuracy < accuracy_threshold:
        reasons.append(f"accuracy {accuracy:.4f} < {accuracy_threshold:.4f}")
    if micro_f1 < micro_f1_threshold:
        reasons.append(f"micro_f1 {micro_f1:.4f} < {micro_f1_threshold:.4f}")
    low_classes = {
        label: score
        for label, score in metrics.get("per_class_f1", {}).items()
        if float(score) < min_class_f1_threshold
    }
    if low_classes:
        reasons.append(f"per-class F1 below threshold: {low_classes}")
    return reasons


def build_release_id(metrics: dict[str, Any]) -> str:
    run_id = str(metrics.get("run_id", "") or "")[:8]
    stamp = datetime.now(timezone.utc).strftime("english_emotion__%Y%m%d_%H%M%S")
    return f"{stamp}__{run_id}" if run_id else stamp


def run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    subprocess.run(cmd, check=True, env=env)


def sync_current_artifacts(release_dir: Path, current_dir: Path) -> dict[str, str]:
    """Copy/link ignored local artifacts from a promoted release into current."""
    release_artifacts = release_dir / "artifacts"
    current_artifacts = current_dir / "artifacts"
    current_artifacts.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}

    dataset_src = release_artifacts / "dataset"
    dataset_dst = current_artifacts / "dataset"
    if dataset_src.exists():
        if dataset_dst.exists() or dataset_dst.is_symlink():
            if dataset_dst.is_dir() and not dataset_dst.is_symlink():
                shutil.rmtree(dataset_dst)
            else:
                dataset_dst.unlink()
        shutil.copytree(dataset_src, dataset_dst)
        paths["dataset_snapshot"] = str(dataset_dst)

    report_src = release_artifacts / "reports"
    report_dst = current_artifacts / "reports"
    if report_src.exists():
        if report_dst.exists() or report_dst.is_symlink():
            if report_dst.is_dir() and not report_dst.is_symlink():
                shutil.rmtree(report_dst)
            else:
                report_dst.unlink()
        shutil.copytree(report_src, report_dst)
        paths["report"] = str(report_dst)

    model_src = release_artifacts / "model"
    model_dst = current_artifacts / "model"
    if model_src.exists() or model_src.is_symlink():
        if model_dst.exists() or model_dst.is_symlink():
            if model_dst.is_dir() and not model_dst.is_symlink():
                shutil.rmtree(model_dst)
            else:
                model_dst.unlink()
        target = model_src.resolve()
        try:
            model_dst.symlink_to(target, target_is_directory=True)
        except OSError:
            shutil.copytree(target, model_dst)
        paths["model_artifact"] = str(model_dst)

    artifact_paths_path = current_dir / "artifact_paths.json"
    artifact_paths_path.write_text(json.dumps(paths, indent=2, ensure_ascii=False), encoding="utf-8")
    return paths


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", required=True, help="Training metrics JSON from model/train.py.")
    parser.add_argument("--dataset-manifest", required=True, help="Dataset manifest JSON.")
    parser.add_argument("--dataset-path", default="", help="Optional dataset CSV snapshot path.")
    parser.add_argument("--report", default="docs/reports/english_emotion_dataset_report.md")
    parser.add_argument("--model-uri", default="", help="MLflow model URI. Defaults to metrics.model_uri.")
    parser.add_argument("--current-dir", default="deployment/current")
    parser.add_argument("--releases-dir", default="deployment/releases")
    parser.add_argument("--requested-by", default="manual")
    parser.add_argument("--source-sha", default="")
    parser.add_argument("--macro-f1-threshold", type=float, default=0.65)
    parser.add_argument("--accuracy-threshold", type=float, default=0.80)
    parser.add_argument("--micro-f1-threshold", type=float, default=0.80)
    parser.add_argument("--min-class-f1-threshold", type=float, default=0.30)
    parser.add_argument("--promote-script", default="scripts/promote_english_emotion_release.py")
    parser.add_argument("--archive-script", default="scripts/archive_english_emotion_release.py")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metrics_path = Path(args.metrics)
    dataset_manifest_path = Path(args.dataset_manifest)
    dataset_path = Path(args.dataset_path) if args.dataset_path else Path(str(read_json(metrics_path).get("dataset_path", "")))
    current_dir = Path(args.current_dir)
    releases_dir = Path(args.releases_dir)

    metrics = read_json(metrics_path)
    if not str(dataset_path):
        dataset_path = Path(str(metrics.get("dataset_path", "")))
    ensure_dataset_manifest(dataset_manifest_path, metrics, dataset_path)
    current_release_path = current_dir / "release.json"
    current_metrics: dict[str, Any] | None = None
    if current_release_path.exists():
        current_metrics = read_json(current_release_path).get("metrics", {})

    env = os.environ.copy()
    better = is_better_than_current(metrics, current_metrics)
    reasons = gate_reasons(
        metrics,
        macro_f1_threshold=args.macro_f1_threshold,
        accuracy_threshold=args.accuracy_threshold,
        micro_f1_threshold=args.micro_f1_threshold,
        min_class_f1_threshold=args.min_class_f1_threshold,
    )
    should_promote = better and not reasons
    if should_promote:
        status = "promoted"
    elif better:
        status = "archived_gate_failed"
    else:
        status = "archived_not_better"

    release_id = build_release_id(metrics)
    release_dir = releases_dir / release_id
    archive_cmd = [
        sys.executable,
        args.archive_script,
        "--metrics",
        str(metrics_path),
        "--dataset-manifest",
        str(dataset_manifest_path),
        "--report",
        args.report,
        "--release-id",
        release_id,
        "--status",
        status,
    ]
    if str(dataset_path):
        archive_cmd.extend(["--dataset-path", str(dataset_path)])
    if args.model_uri or metrics.get("model_uri"):
        archive_cmd.extend(["--model-uri", args.model_uri or str(metrics.get("model_uri", ""))])
    run(archive_cmd, env=env)

    decision = {
        "status": status,
        "new_score": metric_tuple(metrics),
        "current_score": metric_tuple(current_metrics or {}) if current_metrics else None,
        "gate_reasons": reasons,
        "release_id": release_id,
    }
    (release_dir / "promotion_decision.json").write_text(
        json.dumps(decision, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    if should_promote:
        current_dir.mkdir(parents=True, exist_ok=True)
        artifact_paths = sync_current_artifacts(release_dir, current_dir)
        artifact_paths_json = current_dir / "artifact_paths.json"
        promote_cmd = [
            sys.executable,
            args.promote_script,
            "--metrics",
            str(metrics_path),
            "--dataset-manifest",
            str(dataset_manifest_path),
            "--current-dir",
            str(current_dir),
            "--releases-dir",
            str(releases_dir),
            "--requested-by",
            args.requested_by,
            "--source-sha",
            args.source_sha,
            "--release-id",
            release_id,
            "--artifact-paths-json",
            str(artifact_paths_json),
            "--macro-f1-threshold",
            str(args.macro_f1_threshold),
            "--accuracy-threshold",
            str(args.accuracy_threshold),
            "--micro-f1-threshold",
            str(args.micro_f1_threshold),
            "--min-class-f1-threshold",
            str(args.min_class_f1_threshold),
        ]
        if str(dataset_path):
            # promote script does not snapshot the dataset itself, but passing the
            # path keeps the command surface symmetric for future extensions.
            pass
        if args.model_uri or metrics.get("model_uri"):
            promote_cmd.extend(["--model-uri", args.model_uri or str(metrics.get("model_uri", ""))])
        try:
            run(promote_cmd, env=env)
            # Keep artifact snapshots after promote script rewrites current metadata.
            if artifact_paths:
                current_release = read_json(current_dir / "release.json")
                current_release["artifact_paths"] = artifact_paths
                (current_dir / "release.json").write_text(
                    json.dumps(current_release, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
            print("Finalize result: promoted to current")
        except subprocess.CalledProcessError as exc:
            print(f"Finalize result: archived to releases only; promotion failed with exit code {exc.returncode}")
    else:
        print(f"Finalize result: {status}; current kept as-is")
        print(f"Current score: {metric_tuple(current_metrics or {}) if current_metrics else 'none'}")
        print(f"New score: {metric_tuple(metrics)}")
        if reasons:
            print("Gate reasons: " + "; ".join(reasons))


if __name__ == "__main__":
    main()
