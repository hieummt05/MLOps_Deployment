#!/usr/bin/env python3
"""Copy the latest deployment-ready artifacts into deployment/current and archive old versions."""

from __future__ import annotations

import argparse
import shutil
from datetime import datetime, timezone
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def has_files(path: Path) -> bool:
    return path.exists() and any(path.iterdir())


def build_release_dir(release_root: Path, dataset: Path, release_name: str) -> Path:
    if release_name:
        return release_root / release_name
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return release_root / f"{dataset.stem}__{timestamp}"


def archive_current(deployment_dir: Path, release_root: Path, dataset: Path, release_name: str) -> Path | None:
    if not has_files(deployment_dir):
        return None

    release_dir = build_release_dir(release_root, dataset, release_name)
    release_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(deployment_dir, release_dir)
    shutil.rmtree(deployment_dir)
    return release_dir


def write_manifest(
    path: Path,
    *,
    dataset_src: Path,
    sentiment_src: Path,
    user_need_src: Path,
    benchmark_src: Path,
    finalization_src: Path,
    sentiment_label: str,
    user_need_label: str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Deployment artifact manifest\n\n")
        handle.write(f"- Generated at: `{generated_at}`\n")
        handle.write(f"- Train dataset source: `{dataset_src}`\n")
        handle.write(f"- Sentiment deploy model source: `{sentiment_src}`\n")
        handle.write(f"- User-need deploy model source: `{user_need_src}`\n")
        handle.write(f"- Benchmark report source: `{benchmark_src}`\n")
        handle.write(f"- Finalization report source: `{finalization_src}`\n\n")
        handle.write("## Selected deploy models\n\n")
        handle.write(f"- Sentiment: `{sentiment_label}`\n")
        handle.write(f"- User need: `{user_need_label}`\n\n")
        handle.write("## Notes\n\n")
        handle.write("- Thu muc nay chua artifact de trich xuat/deploy nhanh.\n")
        handle.write("- Thu muc `deployment/current/` chi giu ban moi nhat.\n")
        handle.write("- Ban truoc do se duoc luu trong `deployment/releases/` khi cap nhat artifact.\n")
        handle.write("- Khi co benchmark moi, chay lai `scripts/sync_deployment_artifacts.py` de cap nhat.\n")


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        default=str(root / "data" / "processed" / "google_play_reviews_gold_v3_progress.csv"),
        help="Train dataset to copy into deployment/current.",
    )
    parser.add_argument(
        "--sentiment-model",
        default=str(
            root
            / "models"
            / "benchmarks"
            / "google_play_gold_v3_progress"
            / "lr"
            / "sentiment"
            / "model.joblib"
        ),
        help="Sentiment model artifact to deploy.",
    )
    parser.add_argument(
        "--user-need-model",
        default=str(
            root
            / "models"
            / "benchmarks"
            / "google_play_gold_v3_progress"
            / "svm"
            / "user_need"
            / "model.joblib"
        ),
        help="User-need model artifact to deploy.",
    )
    parser.add_argument(
        "--benchmark-report",
        default=str(root / "reports" / "benchmarks" / "google_play_gold_v3_progress" / "comparison.md"),
        help="Benchmark report to copy.",
    )
    parser.add_argument(
        "--finalization-report",
        default=str(root / "reports" / "google_play_reviews_finalization_v3_progress.md"),
        help="Finalization report to copy.",
    )
    parser.add_argument(
        "--deployment-dir",
        default=str(root / "deployment" / "current"),
        help="Target deployment artifact directory.",
    )
    parser.add_argument(
        "--release-root",
        default=str(root / "deployment" / "releases"),
        help="Directory used to archive previous deployment/current versions.",
    )
    parser.add_argument(
        "--release-name",
        default="",
        help="Optional release directory name for the archived previous current version.",
    )
    parser.add_argument(
        "--sentiment-model-label",
        default="TF-IDF + Logistic Regression",
        help="Friendly label for the selected sentiment model.",
    )
    parser.add_argument(
        "--user-need-model-label",
        default="TF-IDF + LinearSVM",
        help="Friendly label for the selected user-need model.",
    )
    return parser.parse_args()


def ensure_exists(path: Path, label: str) -> None:
    if not path.exists():
        raise SystemExit(f"{label} not found: {path}")


def main() -> None:
    args = parse_args()
    dataset = Path(args.dataset)
    sentiment_model = Path(args.sentiment_model)
    user_need_model = Path(args.user_need_model)
    benchmark_report = Path(args.benchmark_report)
    finalization_report = Path(args.finalization_report)
    deployment_dir = Path(args.deployment_dir)
    release_root = Path(args.release_root)

    ensure_exists(dataset, "Dataset")
    ensure_exists(sentiment_model, "Sentiment model")
    ensure_exists(user_need_model, "User-need model")
    ensure_exists(benchmark_report, "Benchmark report")
    ensure_exists(finalization_report, "Finalization report")

    archived_release = archive_current(deployment_dir, release_root, dataset, args.release_name)

    copy_file(dataset, deployment_dir / "datasets" / dataset.name)
    copy_file(sentiment_model, deployment_dir / "models" / "sentiment" / "model.joblib")
    copy_file(user_need_model, deployment_dir / "models" / "user_need" / "model.joblib")
    copy_file(benchmark_report, deployment_dir / "reports" / benchmark_report.name)
    copy_file(finalization_report, deployment_dir / "reports" / finalization_report.name)

    write_manifest(
        deployment_dir / "DEPLOYMENT_ARTIFACTS.md",
        dataset_src=dataset,
        sentiment_src=sentiment_model,
        user_need_src=user_need_model,
        benchmark_src=benchmark_report,
        finalization_src=finalization_report,
        sentiment_label=args.sentiment_model_label,
        user_need_label=args.user_need_model_label,
    )

    print(f"Deployment dir: {deployment_dir}")
    print(f"Dataset copied: {deployment_dir / 'datasets' / dataset.name}")
    print(f"Sentiment model copied: {deployment_dir / 'models' / 'sentiment' / 'model.joblib'}")
    print(f"User-need model copied: {deployment_dir / 'models' / 'user_need' / 'model.joblib'}")
    print(f"Manifest: {deployment_dir / 'DEPLOYMENT_ARTIFACTS.md'}")
    if archived_release is not None:
        print(f"Archived previous current into: {archived_release}")
    else:
        print("Archived previous current into: (khong co ban cu de luu)")


if __name__ == "__main__":
    main()
