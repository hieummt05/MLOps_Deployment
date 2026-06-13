#!/usr/bin/env python3
"""Train multiple repo models on one dataset and write a comparison report."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


MODEL_SPECS = {
    "lr": {
        "label": "TF-IDF + Logistic Regression",
        "script": "scripts/train_baseline_lr.py",
    },
    "svm": {
        "label": "TF-IDF + LinearSVM",
        "script": "scripts/train_baseline_svm.py",
    },
    "mlp": {
        "label": "TF-IDF + MLP",
        "script": "scripts/train_baseline_mlp.py",
    },
    "bilstm": {
        "label": "BiLSTM",
        "script": "scripts/train_bilstm.py",
    },
}
TASKS = ("sentiment", "user_need")


def run_command(command: list[str], log_path: Path) -> tuple[bool, str]:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        "\n".join(
            [
                f"Command: {' '.join(command)}",
                "",
                "STDOUT:",
                result.stdout.strip(),
                "",
                "STDERR:",
                result.stderr.strip(),
                "",
                f"Exit code: {result.returncode}",
            ]
        ).strip()
        + "\n",
        encoding="utf-8",
    )
    return result.returncode == 0, result.stderr.strip() or result.stdout.strip()


def load_metrics(report_dir: Path, task: str) -> dict | None:
    metrics_path = report_dir / f"{task}_metrics.json"
    if not metrics_path.exists():
        return None
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    data["metrics_path"] = str(metrics_path)
    return data


def best_model_name(items: list[dict], task: str, metric: str) -> str | None:
    valid_items = [item for item in items if task in item.get("metrics", {})]
    if not valid_items:
        return None
    return max(valid_items, key=lambda item: item["metrics"][task].get(metric, float("-inf")))["label"]


def write_markdown_report(
    path: Path,
    *,
    experiment_name: str,
    input_path: str,
    models: list[dict],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Bao cao benchmark model\n\n")
        handle.write(f"- Experiment: `{experiment_name}`\n")
        handle.write(f"- Input dataset: `{input_path}`\n")
        handle.write(f"- So model da chay: `{len(models)}`\n\n")

        for task in TASKS:
            best_macro = best_model_name(models, task, "macro_f1")
            handle.write(f"## Task: `{task}`\n\n")
            handle.write("| Model | Status | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |\n")
            handle.write("|---|---|---:|---:|---:|---|\n")
            for item in models:
                metrics = item.get("metrics", {}).get(task)
                if not metrics:
                    note = item.get("error", "Khong co metrics.")
                    handle.write(f"| `{item['label']}` | `failed` | - | - | - | {note} |\n")
                    continue

                notes: list[str] = []
                if item["label"] == best_macro:
                    notes.append("best_macro_f1")
                removed = metrics.get("removed_labels")
                if removed:
                    notes.append(f"removed={removed}")
                handle.write(
                    f"| `{item['label']}` | `trained` | {metrics['accuracy']:.4f} | "
                    f"{metrics['macro_f1']:.4f} | {metrics['weighted_f1']:.4f} | "
                    f"{', '.join(notes)} |\n"
                )
            handle.write("\n")

        handle.write("## File dau ra\n\n")
        for item in models:
            handle.write(f"- `{item['label']}` log: `{item['log_path']}`\n")
            if "report_dir" in item:
                handle.write(f"- `{item['label']}` report dir: `{item['report_dir']}`\n")


def write_csv_summary(path: Path, models: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "task",
                "model_id",
                "model_name",
                "status",
                "accuracy",
                "macro_f1",
                "weighted_f1",
                "metrics_path",
                "log_path",
            ],
        )
        writer.writeheader()
        for item in models:
            for task in TASKS:
                metrics = item.get("metrics", {}).get(task, {})
                writer.writerow(
                    {
                        "task": task,
                        "model_id": item["model_id"],
                        "model_name": item["label"],
                        "status": "trained" if metrics else "failed",
                        "accuracy": metrics.get("accuracy", ""),
                        "macro_f1": metrics.get("macro_f1", ""),
                        "weighted_f1": metrics.get("weighted_f1", ""),
                        "metrics_path": metrics.get("metrics_path", ""),
                        "log_path": item["log_path"],
                    }
                )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        required=True,
        help="Training-ready CSV that contains final_sentiment and final_user_need.",
    )
    parser.add_argument("--text-column", default="cleaned_text", help="Text column used as model input.")
    parser.add_argument(
        "--models",
        default="lr,svm,mlp",
        help="Comma-separated list of models: lr,svm,mlp,bilstm.",
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable used for lr/svm/mlp scripts.",
    )
    parser.add_argument(
        "--bilstm-python",
        help="Optional Python executable for BiLSTM if it needs a different environment.",
    )
    parser.add_argument(
        "--experiment-name",
        default="expanded_dataset_benchmark",
        help="Folder name under models/benchmarks and reports/benchmarks.",
    )
    parser.add_argument("--min-class-count", type=int, default=2, help="Minimum samples required per class.")
    parser.add_argument("--test-ratio", type=float, default=0.2, help="Test split ratio.")
    parser.add_argument("--max-features", type=int, default=5000, help="Maximum TF-IDF features for classic models.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    selected_models = [item.strip() for item in args.models.split(",") if item.strip()]
    reports_root = Path("reports/benchmarks") / args.experiment_name
    models_root = Path("models/benchmarks") / args.experiment_name
    reports_root.mkdir(parents=True, exist_ok=True)
    models_root.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []

    for model_id in selected_models:
        spec = MODEL_SPECS.get(model_id)
        if not spec:
            results.append(
                {
                    "model_id": model_id,
                    "label": model_id,
                    "error": "Model khong duoc ho tro.",
                    "log_path": str(reports_root / f"{model_id}.log"),
                }
            )
            continue

        report_dir = reports_root / model_id
        model_dir = models_root / model_id
        log_path = reports_root / f"{model_id}.log"
        python_bin = args.bilstm_python if model_id == "bilstm" and args.bilstm_python else args.python
        command = [
            python_bin,
            spec["script"],
            "--input",
            args.input,
            "--text-column",
            args.text_column,
            "--min-class-count",
            str(args.min_class_count),
            "--test-ratio",
            str(args.test_ratio),
            "--model-dir",
            str(model_dir),
            "--report-dir",
            str(report_dir),
        ]
        if model_id != "bilstm":
            command.extend(["--max-features", str(args.max_features)])

        ok, message = run_command(command, log_path)
        result = {
            "model_id": model_id,
            "label": spec["label"],
            "log_path": str(log_path),
            "report_dir": str(report_dir),
        }
        if not ok:
            result["error"] = message or "Train script failed."
            results.append(result)
            continue

        task_metrics: dict[str, dict] = {}
        for task in TASKS:
            metrics = load_metrics(report_dir, task)
            if metrics:
                task_metrics[task] = metrics
        if not task_metrics:
            result["error"] = "Train script chay xong nhung khong tim thay metrics."
        else:
            result["metrics"] = task_metrics
        results.append(result)

    write_markdown_report(
        reports_root / "comparison.md",
        experiment_name=args.experiment_name,
        input_path=args.input,
        models=results,
    )
    write_csv_summary(reports_root / "comparison.csv", results)

    print(f"Benchmark models: {', '.join(selected_models)}")
    print(f"Comparison report: {reports_root / 'comparison.md'}")
    print(f"Comparison CSV: {reports_root / 'comparison.csv'}")


if __name__ == "__main__":
    main()
