#!/usr/bin/env python3
"""Archive one English emotion training run into deployment/releases.

The release folder keeps tracked metadata in Git and stores large artifacts in
an ignored `artifacts/` subtree so the local workspace can compare model and
dataset versions without bloating the repository.
"""

from __future__ import annotations

import argparse
import json
import shutil
import os
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import mlflow


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_copy_file(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def safe_copy_tree(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    try:
        src_resolved = src.resolve()
        dst_resolved = dst.resolve()
        if dst_resolved == src_resolved or dst_resolved.is_relative_to(src_resolved):
            print(f"Warning: refusing to copy recursive model path: {src}")
            return False
    except Exception:
        pass
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return True


def safe_link_path(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    if dst.exists() or dst.is_symlink():
        if dst.is_dir() and not dst.is_symlink():
            shutil.rmtree(dst)
        else:
            dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.symlink_to(src, target_is_directory=src.is_dir())
    return True


def parse_file_tracking_uri(value: str | None) -> Path | None:
    if not value:
        return None
    if value.startswith("file:"):
        parsed = urlparse(value)
        return Path(parsed.path)
    return Path(value)


def run_id_from_model_uri(model_uri: str) -> str:
    if model_uri.startswith("runs:/"):
        rest = model_uri[len("runs:/") :].lstrip("/")
        return rest.split("/", 1)[0]
    return ""


def find_model_in_file_store(model_uri: str, run_id: str, tracking_uri: str | None) -> Path | None:
    root = parse_file_tracking_uri(tracking_uri)
    if root is None or not root.exists() or not run_id:
        return None
    artifact_name = "model"
    if model_uri.startswith("runs:/"):
        rest = model_uri[len("runs:/") :].lstrip("/")
        parts = rest.split("/", 1)
        if len(parts) == 2 and parts[1]:
            artifact_name = parts[1]
    for candidate in root.glob(f"*/{run_id}/artifacts/{artifact_name}"):
        if candidate.exists():
            return candidate
    for candidate in root.glob(f"*/{run_id}/artifacts/model"):
        if candidate.exists():
            return candidate
    for candidate in root.glob(f"*/{run_id}/artifacts/hf_model"):
        if candidate.exists():
            return candidate
    return None


def find_model_in_previous_releases(release_root: Path, current_release_id: str, run_id: str) -> Path | None:
    if not run_id:
        return None
    for release_json in sorted(release_root.glob("english_emotion__*/release.json"), reverse=True):
        if release_json.parent.name == current_release_id:
            continue
        try:
            metadata = read_json(release_json)
        except Exception:
            continue
        if str(metadata.get("run_id", "")) != run_id:
            continue
        artifact_path_raw = str(metadata.get("artifact_paths", {}).get("model_artifact", "")).strip()
        candidates = []
        if artifact_path_raw and artifact_path_raw != ".":
            candidates.append(Path(artifact_path_raw))
        candidates.append(release_json.parent / "artifacts" / "model")
        for candidate in candidates:
            if not candidate.exists():
                continue
            if candidate.is_dir():
                if any((candidate / marker).exists() for marker in ("MLmodel", "python_model.pkl", "model.safetensors")):
                    return candidate
            elif candidate.is_file():
                return candidate
    return None


def resolve_model_artifact(model_uri: str, release_root: Path, release_id: str, run_id: str) -> Path | None:
    if not model_uri:
        return None
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    resolved_run_id = run_id or run_id_from_model_uri(model_uri)

    file_store_path = find_model_in_file_store(model_uri, resolved_run_id, tracking_uri)
    if file_store_path is not None:
        print(f"Using MLflow file-store fallback artifact: {file_store_path}")
        return file_store_path

    release_path = find_model_in_previous_releases(release_root, release_id, resolved_run_id)
    if release_path is not None:
        print(f"Using previous release fallback artifact: {release_path}")
        return release_path

    # For local file-backed runs, a missing run id means MLflow cannot resolve
    # `runs:/...`; skip the API call because it can block on some local stores.
    if model_uri.startswith("runs:/") and parse_file_tracking_uri(tracking_uri) is not None:
        print(f"Warning: local MLflow run artifact not found for {model_uri}")
        return None

    try:
        local_path = mlflow.artifacts.download_artifacts(artifact_uri=model_uri)
        return Path(local_path)
    except Exception as exc:  # pragma: no cover - best-effort archival
        print(f"Warning: could not download model artifact from {model_uri}: {exc}")
    return None


def release_id_from(metrics: dict[str, Any], explicit_release_id: str) -> str:
    if explicit_release_id:
        return explicit_release_id
    run_id = str(metrics.get("run_id", "") or "")[:8]
    base = f"english_emotion__{utc_stamp()}"
    return f"{base}__{run_id}" if run_id else base


def build_dataset_manifest(path: Path, metrics: dict[str, Any], dataset_path: Path) -> dict[str, Any]:
    if path.exists():
        return read_json(path)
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
        "generated_from": "metrics_fallback",
        "missing_manifest_path": str(path),
    }
    print(f"Warning: dataset manifest not found, generated fallback manifest: {path}")
    return manifest


def write_release_summary(path: Path, metadata: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    metrics = metadata.get("metrics", {})
    artifacts = metadata.get("artifact_paths", {})
    lines = [
        "# English Emotion Release",
        "",
        f"- Release ID: `{metadata.get('release_id', '')}`",
        f"- Archived at: `{metadata.get('archived_at', '')}`",
        f"- Status: `{metadata.get('status', '')}`",
        f"- Run ID: `{metadata.get('run_id', '')}`",
        f"- Model URI: `{metadata.get('model_uri', '')}`",
        f"- Dataset path: `{metadata.get('dataset_path', '')}`",
        f"- Dataset rows: `{metadata.get('dataset_rows', '')}`",
        f"- Review rows: `{metadata.get('review_rows', '')}`",
        f"- Accuracy: `{metrics.get('accuracy', '')}`",
        f"- Micro-F1: `{metrics.get('micro_f1', '')}`",
        f"- Macro-F1: `{metrics.get('macro_f1', '')}`",
        f"- Weighted-F1: `{metrics.get('weighted_f1', '')}`",
        "",
        "## Stored artifacts",
        "",
        f"- release.json: `{path.parent / 'release.json'}`",
        f"- metrics.json: `{path.parent / 'metrics.json'}`",
        f"- dataset_manifest.json: `{path.parent / 'dataset_manifest.json'}`",
        f"- summary: `{path}`",
        f"- dataset snapshot: `{artifacts.get('dataset_snapshot', '')}`",
        f"- model artifact: `{artifacts.get('model_artifact', '')}`",
        f"- report: `{artifacts.get('report', '')}`",
        "",
        "## Notes",
        "",
        "- `artifacts/` is ignored by Git on purpose.",
        "- `deployment/current/` remains the active promoted snapshot.",
        "- This release folder is for comparison and reproducibility, not automatic promotion.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_index(release_root: Path, current_release: dict[str, Any] | None = None) -> None:
    release_json_paths = sorted(release_root.glob("english_emotion__*/release.json"))
    releases: list[dict[str, Any]] = []
    for path in release_json_paths:
        try:
            releases.append(read_json(path))
        except Exception:
            continue
    releases.sort(key=lambda item: item.get("archived_at", ""), reverse=True)

    lines = [
        "# English Emotion Release Index",
        "",
        "This index lists archived English emotion training runs stored under `deployment/releases/`.",
        "",
    ]
    if current_release:
        lines.extend(
            [
                "## Most recent archive",
                "",
                f"- Release ID: `{current_release.get('release_id', '')}`",
                f"- Archived at: `{current_release.get('archived_at', '')}`",
                f"- Status: `{current_release.get('status', '')}`",
                f"- Run ID: `{current_release.get('run_id', '')}`",
                f"- Macro-F1: `{current_release.get('metrics', {}).get('macro_f1', '')}`",
                f"- Accuracy: `{current_release.get('metrics', {}).get('accuracy', '')}`",
                "",
            ]
        )

    lines.extend(
        [
            f"## Archived releases",
            "",
            f"- Total archived releases: `{len(releases)}`",
            "",
            "| Release ID | Status | Archived at | Run ID | Rows | Review rows | Accuracy | Micro-F1 | Macro-F1 | Model URI |",
            "|---|---|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for item in releases:
        metrics = item.get("metrics", {})
        micro_f1 = metrics.get("micro_f1", metrics.get("accuracy", ""))
        lines.append(
            f"| `{item.get('release_id', '')}` | "
            f"`{item.get('status', '')}` | "
            f"`{item.get('archived_at', '')}` | "
            f"`{item.get('run_id', '')}` | "
            f"{item.get('dataset_rows', '')} | "
            f"{item.get('review_rows', 0)} | "
            f"{metrics.get('accuracy', '')} | "
            f"{micro_f1} | "
            f"{metrics.get('macro_f1', '')} | "
            f"`{item.get('model_uri', '')}` |"
        )

    (release_root / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", required=True, help="Metrics JSON written by model/train.py.")
    parser.add_argument("--dataset-manifest", required=True, help="Dataset manifest JSON.")
    parser.add_argument("--model-uri", default="", help="MLflow model URI. Defaults to metrics.model_uri.")
    parser.add_argument("--dataset-path", default="", help="Optional override for the dataset CSV to snapshot.")
    parser.add_argument("--report", default="docs/reports/english_emotion_dataset_report.md", help="Optional report to snapshot.")
    parser.add_argument("--release-root", default="deployment/releases")
    parser.add_argument("--release-id", default="")
    parser.add_argument("--status", default="archived")
    parser.add_argument("--copy-model", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--copy-dataset", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    metrics_path = Path(args.metrics)
    dataset_manifest_path = Path(args.dataset_manifest)
    report_path = Path(args.report)
    release_root = Path(args.release_root)

    metrics = read_json(metrics_path)
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    model_uri = args.model_uri or str(metrics.get("model_uri", ""))
    release_id = release_id_from(metrics, args.release_id)
    dataset_path = Path(args.dataset_path or metrics.get("dataset_path", ""))
    dataset_manifest = build_dataset_manifest(dataset_manifest_path, metrics, dataset_path)
    if not str(dataset_path):
        dataset_path = Path(str(dataset_manifest.get("dataset_path", "")))
    release_dir = release_root / release_id
    artifact_dir = release_dir / "artifacts"
    dataset_snapshot_dir = artifact_dir / "dataset"
    model_snapshot_dir = artifact_dir / "model"
    report_snapshot_dir = artifact_dir / "reports"

    if release_dir.exists():
        shutil.rmtree(release_dir)
    release_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    archived_at = datetime.now(timezone.utc).isoformat()
    release_model_path = (
        resolve_model_artifact(model_uri, release_root, release_id, str(metrics.get("run_id", "")))
        if args.copy_model
        else None
    )

    dataset_snapshot_path = dataset_snapshot_dir / (dataset_path.name or "english_emotion_train.csv")
    report_snapshot_path = report_snapshot_dir / report_path.name
    model_snapshot_target = model_snapshot_dir

    copied_dataset = False
    copied_model = False
    copied_report = False
    if args.copy_dataset and dataset_path.exists():
        copied_dataset = safe_copy_file(dataset_path, dataset_snapshot_path)
    if release_model_path is not None and args.copy_model:
        if release_model_path.is_dir():
            try:
                prefer_link = release_model_path.resolve().is_relative_to(release_root.resolve())
            except Exception:
                prefer_link = False
            if prefer_link:
                copied_model = safe_link_path(release_model_path, model_snapshot_target)
            else:
                copied_model = safe_copy_tree(release_model_path, model_snapshot_target)
        else:
            model_snapshot_target = model_snapshot_dir / release_model_path.name
            copied_model = safe_copy_file(release_model_path, model_snapshot_target)
    if report_path.exists():
        copied_report = safe_copy_file(report_path, report_snapshot_path)

    release_metadata = {
        "release_id": release_id,
        "archived_at": archived_at,
        "status": args.status,
        "run_id": metrics.get("run_id", ""),
        "model_uri": model_uri,
        "dataset_path": str(dataset_path),
        "dataset_rows": dataset_manifest.get("rows", dataset_manifest.get("final_rows", 0)),
        "review_rows": dataset_manifest.get("review_rows", 0),
        "dataset_sha256": dataset_manifest.get("dataset_sha256", ""),
        "metrics": {
            "accuracy": metrics.get("accuracy", ""),
            "micro_f1": metrics.get("micro_f1", metrics.get("accuracy", "")),
            "macro_f1": metrics.get("macro_f1", ""),
            "weighted_f1": metrics.get("weighted_f1", ""),
            "eval_loss": metrics.get("eval_loss", ""),
        },
        "source_paths": {
            "metrics": str(metrics_path),
            "dataset_manifest": str(dataset_manifest_path),
            "report": str(report_path),
        },
        "artifact_paths": {
            "dataset_snapshot": str(dataset_snapshot_path if copied_dataset else ""),
            "model_artifact": str(model_snapshot_target if copied_model else ""),
            "report": str(report_snapshot_path if copied_report else ""),
        },
    }

    (release_dir / "release.json").write_text(json.dumps(release_metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    (release_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    (release_dir / "dataset_manifest.json").write_text(
        json.dumps(dataset_manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    write_release_summary(release_dir / "DEPLOYMENT_ARTIFACTS.md", release_metadata)
    build_index(release_root, release_metadata)

    print(f"Release archived: {release_id}")
    print(f"Release dir: {release_dir}")
    print(f"Release index: {release_root / 'INDEX.md'}")
    print(f"Dataset snapshot copied: {copied_dataset}")
    print(f"Model artifact copied: {copied_model}")
    print(f"Report copied: {copied_report}")


if __name__ == "__main__":
    main()
