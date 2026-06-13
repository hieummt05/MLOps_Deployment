#!/usr/bin/env python3
"""Log the currently selected deployment models to MLflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import mlflow


CURRENT_SPECS = [
    {
        "task": "sentiment",
        "model_name": "tfidf_lr",
        "checkpoint": "google_play_gold_v3_progress",
        "metrics": "reports/benchmarks/google_play_gold_v3_progress/lr/sentiment_metrics.json",
        "predictions": "reports/benchmarks/google_play_gold_v3_progress/lr/sentiment_predictions.csv",
        "model_dir": "models/benchmarks/google_play_gold_v3_progress/lr/sentiment",
        "benchmark_report": "reports/benchmarks/google_play_gold_v3_progress/comparison.md",
    },
    {
        "task": "user_need",
        "model_name": "tfidf_svm",
        "checkpoint": "google_play_gold_v5_sentiment500",
        "metrics": "reports/benchmarks/google_play_gold_v5_sentiment500/svm/user_need_metrics.json",
        "predictions": "reports/benchmarks/google_play_gold_v5_sentiment500/svm/user_need_predictions.csv",
        "model_dir": "models/benchmarks/google_play_gold_v5_sentiment500/svm/user_need",
        "benchmark_report": "reports/benchmarks/google_play_gold_v5_sentiment500/comparison.md",
    },
]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def log_spec(root: Path, spec: dict, experiment_name: str) -> None:
    metrics_path = root / spec["metrics"]
    predictions_path = root / spec["predictions"]
    model_dir = root / spec["model_dir"]
    benchmark_report = root / spec["benchmark_report"]
    deployment_report = root / "reports" / "deployment_hybrid_selection_2026-03-29.md"
    deployment_manifest = root / "deployment" / "current" / "DEPLOYMENT_ARTIFACTS.md"

    if not metrics_path.exists():
        print(f"skip {spec['task']}: missing metrics at {metrics_path}")
        return

    data = load_json(metrics_path)
    run_name = f"current_{spec['task']}_{spec['model_name']}_{spec['checkpoint']}"
    mlflow.set_experiment(experiment_name)

    with mlflow.start_run(run_name=run_name):
        mlflow.set_tags(
            {
                "deployment_stage": "current",
                "selection_mode": "hybrid",
                "task": spec["task"],
                "model_name": spec["model_name"],
                "checkpoint": spec["checkpoint"],
            }
        )

        mlflow.log_params(
            {
                "task": spec["task"],
                "model_name": spec["model_name"],
                "checkpoint": spec["checkpoint"],
                "train_size": data.get("train_size"),
                "test_size": data.get("test_size"),
            }
        )

        for metric_name in ("accuracy", "macro_f1", "weighted_f1"):
            value = data.get(metric_name)
            if isinstance(value, (int, float)):
                mlflow.log_metric(metric_name, value)

        for label, count in data.get("label_counts", {}).items():
            mlflow.log_param(f"label_count__{label}", count)

        mlflow.log_artifact(str(metrics_path), artifact_path="metrics")
        if predictions_path.exists():
            mlflow.log_artifact(str(predictions_path), artifact_path="predictions")
        if benchmark_report.exists():
            mlflow.log_artifact(str(benchmark_report), artifact_path="reports")
        if deployment_report.exists():
            mlflow.log_artifact(str(deployment_report), artifact_path="reports")
        if deployment_manifest.exists():
            mlflow.log_artifact(str(deployment_manifest), artifact_path="reports")
        if model_dir.exists():
            mlflow.log_artifacts(str(model_dir), artifact_path="model_files")

        print(
            f"logged {run_name}: "
            f"accuracy={data.get('accuracy'):.4f}, macro_f1={data.get('macro_f1'):.4f}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".", help="Project root.")
    parser.add_argument(
        "--tracking-uri",
        default="sqlite:///mlflow.db",
        help="MLflow tracking URI.",
    )
    parser.add_argument(
        "--experiment",
        default="momo-current-deployment",
        help="MLflow experiment name.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.project_root).resolve()
    mlflow.set_tracking_uri(args.tracking_uri)

    print(f"project_root={root}")
    print(f"tracking_uri={args.tracking_uri}")
    print(f"experiment={args.experiment}")

    for spec in CURRENT_SPECS:
        log_spec(root, spec, args.experiment)


if __name__ == "__main__":
    main()
