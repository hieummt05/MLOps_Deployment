#!/usr/bin/env python3
"""Refresh 16k review progress by merge + finalize + benchmark."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_step(command: list[str], cwd: Path) -> None:
    print(f"Running: {' '.join(command)}")
    completed = subprocess.run(command, cwd=cwd, check=False)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable to run all steps.",
    )
    parser.add_argument(
        "--base-queue",
        default="annotations/google_play_reviews_corpus_16k_review_queue_prefilled.csv",
        help="Base queue CSV before batch merges.",
    )
    parser.add_argument(
        "--reviewed-dir",
        default="annotations/claude_review_batches_16k_reviewed",
        help="Directory with reviewed batch CSV files.",
    )
    parser.add_argument(
        "--merged-queue-output",
        default="annotations/google_play_reviews_corpus_16k_review_queue_merged.csv",
        help="Merged queue output path.",
    )
    parser.add_argument(
        "--auto-input",
        default="annotations/google_play_reviews_corpus_16k_autolabeled.csv",
        help="Auto-labeled 16k input CSV.",
    )
    parser.add_argument(
        "--candidate-output",
        default="data/processed/google_play_reviews_candidate_v3_progress.csv",
        help="Candidate dataset output path.",
    )
    parser.add_argument(
        "--gold-output",
        default="data/processed/google_play_reviews_gold_v3_progress.csv",
        help="Gold dataset output path.",
    )
    parser.add_argument(
        "--finalize-report",
        default="reports/google_play_reviews_finalization_v3_progress.md",
        help="Finalization report output path.",
    )
    parser.add_argument(
        "--benchmark-models",
        default="lr,svm",
        help="Models passed to run_model_benchmarks.py.",
    )
    parser.add_argument(
        "--experiment-name",
        default="google_play_gold_v3_progress",
        help="Benchmark experiment name.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]

    run_step(
        [
            args.python,
            "scripts/merge_reviewed_batches_into_queue.py",
            "--base-queue",
            args.base_queue,
            "--reviewed-dir",
            args.reviewed_dir,
            "--output",
            args.merged_queue_output,
        ],
        cwd=root,
    )

    run_step(
        [
            args.python,
            "scripts/finalize_momo_dataset.py",
            "--auto-input",
            args.auto_input,
            "--review-input",
            args.merged_queue_output,
            "--candidate-output",
            args.candidate_output,
            "--gold-output",
            args.gold_output,
            "--report",
            args.finalize_report,
        ],
        cwd=root,
    )

    run_step(
        [
            args.python,
            "scripts/run_model_benchmarks.py",
            "--input",
            args.gold_output,
            "--models",
            args.benchmark_models,
            "--experiment-name",
            args.experiment_name,
        ],
        cwd=root,
    )

    print("Refresh complete.")
    print(f"Merged queue: {args.merged_queue_output}")
    print(f"Gold dataset: {args.gold_output}")
    print(f"Finalization report: {args.finalize_report}")
    print(f"Benchmark report: reports/benchmarks/{args.experiment_name}/comparison.md")


if __name__ == "__main__":
    main()
