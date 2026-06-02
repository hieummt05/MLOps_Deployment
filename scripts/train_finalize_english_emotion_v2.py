#!/usr/bin/env python3
"""Validate the V2 150k dataset and print/run train + finalize commands."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shlex
import subprocess
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        return max(0, sum(1 for _ in csv.reader(handle)) - 1)


def shell_join(env: dict[str, str], cmd: list[str]) -> str:
    env_part = " ".join(f"{key}={shlex.quote(value)}" for key, value in env.items())
    cmd_part = " ".join(shlex.quote(part) for part in cmd)
    return f"{env_part} {cmd_part}".strip()


def run_command(env_updates: dict[str, str], cmd: list[str]) -> None:
    env = os.environ.copy()
    env.update(env_updates)
    subprocess.run(cmd, check=True, env=env)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="model/dataset/english_emotion_train.csv")
    parser.add_argument("--manifest", default="data/processed/english_emotion_150k.manifest.json")
    parser.add_argument("--quality-report", default="docs/reports/english_emotion_dataset_quality_report.md")
    parser.add_argument("--metrics-out", default="docs/reports/english_emotion_roberta_v2_150k_metrics.json")
    parser.add_argument("--target-rows", type=int, default=150000)
    parser.add_argument("--min-rows", type=int, default=145000)
    parser.add_argument("--epochs", default="3")
    parser.add_argument("--batch-size", default="4")
    parser.add_argument("--eval-batch-size", default="8")
    parser.add_argument("--gradient-accumulation-steps", default="4")
    parser.add_argument("--fp16", default="true")
    parser.add_argument("--cuda-device", default="0")
    parser.add_argument("--allow-cpu", action="store_true", help="Do not require CUDA for RoBERTa training.")
    parser.add_argument("--tf32", default="true")
    parser.add_argument("--mlflow-tracking-uri", default="file:/tmp/english-emotion-mlruns")
    parser.add_argument("--mlflow-experiment", default="english-emotion-mlops")
    parser.add_argument("--mlflow-model-name", default="english-emotion-roberta")
    parser.add_argument("--python", default="./.mlops-venv/bin/python")
    parser.add_argument("--run-train", action="store_true")
    parser.add_argument("--run-finalize", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset = Path(args.dataset)
    manifest_path = Path(args.manifest)
    report_path = Path(args.quality_report)
    if not dataset.exists():
        raise SystemExit(f"Dataset not found: {dataset}")
    if not manifest_path.exists():
        raise SystemExit(f"Manifest not found: {manifest_path}")
    if not report_path.exists():
        raise SystemExit(f"Quality report not found: {report_path}")

    rows = count_rows(dataset)
    dataset_sha = sha256_file(dataset)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_sha = str(manifest.get("dataset_sha256", ""))
    if rows < args.min_rows:
        raise SystemExit(f"Dataset has {rows} rows, below minimum {args.min_rows}. Run optimizer after adding real candidates.")
    if manifest_sha and manifest_sha != dataset_sha and str(manifest.get("active_dataset_path", "")) == str(dataset):
        raise SystemExit("Manifest SHA does not match active dataset. Re-run optimizer.")

    env = {
        "MLFLOW_TRACKING_URI": args.mlflow_tracking_uri,
        "MLFLOW_EXPERIMENT": args.mlflow_experiment,
        "MLFLOW_MODEL_NAME": args.mlflow_model_name,
        "MODEL_FAMILY": "roberta",
        "EPOCHS": args.epochs,
        "BATCH_SIZE": args.batch_size,
        "EVAL_BATCH_SIZE": args.eval_batch_size,
        "GRADIENT_ACCUMULATION_STEPS": args.gradient_accumulation_steps,
        "FP16": args.fp16,
        "CUDA_VISIBLE_DEVICES": args.cuda_device,
        "REQUIRE_CUDA": "false" if args.allow_cpu else "true",
        "TF32": args.tf32,
    }
    train_cmd = [
        args.python,
        "model/train.py",
        "--dataset",
        str(dataset),
        "--metrics-out",
        args.metrics_out,
    ]
    finalize_cmd = [
        args.python,
        "scripts/finalize_english_emotion_run.py",
        "--metrics",
        args.metrics_out,
        "--dataset-manifest",
        str(manifest_path),
        "--dataset-path",
        str(dataset),
        "--report",
        str(report_path),
    ]

    print(f"Dataset rows: {rows}")
    print(f"Dataset sha256: {dataset_sha}")
    print("\nTrain command:")
    print(shell_join(env, train_cmd))
    print("\nFinalize command:")
    print(shell_join({"MLFLOW_TRACKING_URI": args.mlflow_tracking_uri}, finalize_cmd))

    if args.run_train:
        run_command(env, train_cmd)
    if args.run_finalize:
        run_command({"MLFLOW_TRACKING_URI": args.mlflow_tracking_uri}, finalize_cmd)


if __name__ == "__main__":
    main()
