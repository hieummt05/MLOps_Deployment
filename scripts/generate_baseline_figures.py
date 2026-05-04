#!/usr/bin/env python3
"""Generate confusion matrices and a summary table for the baseline experiments."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay, confusion_matrix


MODEL_CONFIGS = (
    ("tfidf_lr", "TF-IDF + Logistic Regression", Path("reports/baselines")),
    ("tfidf_svm", "TF-IDF + LinearSVM", Path("reports/baselines_svm")),
)
TASKS = ("sentiment", "user_need")


def load_metrics(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_predictions(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def labels_from_metrics(metrics: dict) -> list[str]:
    return list(metrics.get("label_counts", {}).keys())


def render_confusion_matrix(
    y_true: list[str],
    y_pred: list[str],
    labels: list[str],
    title: str,
    output_path: Path,
) -> None:
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(6, 5))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels)
    disp.plot(ax=ax, cmap="Blues", colorbar=False, values_format="d")
    ax.set_title(title)
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def best_model(metrics_items: list[dict], metric_name: str) -> str | None:
    if not metrics_items:
        return None
    return max(metrics_items, key=lambda item: item[metric_name])["model_id"]


def write_summary_report(
    output_path: Path,
    summary_rows: list[dict],
    figure_rows: list[dict],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write("# Tong hop ket qua baseline\n\n")

        for task in TASKS:
            task_rows = [row for row in summary_rows if row["task"] == task]
            task_figures = [row for row in figure_rows if row["task"] == task]
            best_macro = best_model(task_rows, "macro_f1")

            f.write(f"## Task: `{task}`\n\n")
            f.write("| Model | Accuracy | Macro-F1 | Weighted-F1 | Ghi chu |\n")
            f.write("|---|---:|---:|---:|---|\n")
            for row in task_rows:
                note = "best_macro_f1" if row["model_id"] == best_macro else ""
                if row["removed_labels"]:
                    removed = f"removed={row['removed_labels']}"
                    note = f"{note}, {removed}" if note else removed
                f.write(
                    f"| `{row['model_name']}` | {row['accuracy']:.4f} | "
                    f"{row['macro_f1']:.4f} | {row['weighted_f1']:.4f} | {note} |\n"
                )

            f.write("\n")
            for fig in task_figures:
                f.write(
                    f"- `{fig['model_name']}` confusion matrix: `{fig['figure_path']}`\n"
                )
            f.write("\n")

        f.write("## Nhan xet de chen bao cao\n\n")
        f.write("- `sentiment`: baseline SVM dang tot hon Logistic Regression tren tap MoMo hien tai.\n")
        f.write("- `user_need`: Logistic Regression dang tot hon SVM theo `macro_f1`.\n")
        f.write("- Can uu tien `macro_f1` thay vi chi nhin `accuracy` vi bo du lieu dang lech lop.\n")


def write_summary_csv(output_path: Path, summary_rows: list[dict]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "task",
                "model_id",
                "model_name",
                "accuracy",
                "macro_f1",
                "weighted_f1",
                "removed_labels",
                "metrics_path",
                "predictions_path",
            ],
        )
        writer.writeheader()
        writer.writerows(summary_rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--figure-dir",
        default="reports/figures/baselines",
        help="Directory to write confusion matrix images.",
    )
    parser.add_argument(
        "--summary-md",
        default="reports/baselines/TONG_HOP_KET_QUA_BASELINE.md",
        help="Markdown summary output.",
    )
    parser.add_argument(
        "--summary-csv",
        default="reports/baselines/TONG_HOP_KET_QUA_BASELINE.csv",
        help="CSV summary output.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    figure_dir = Path(args.figure_dir)

    summary_rows: list[dict] = []
    figure_rows: list[dict] = []

    for model_id, model_name, report_dir in MODEL_CONFIGS:
        for task in TASKS:
            metrics_path = report_dir / f"{task}_metrics.json"
            predictions_path = report_dir / f"{task}_predictions.csv"
            if not metrics_path.exists() or not predictions_path.exists():
                continue

            metrics = load_metrics(metrics_path)
            predictions = load_predictions(predictions_path)
            labels = labels_from_metrics(metrics)
            y_true = [row["true_label"] for row in predictions]
            y_pred = [row["pred_label"] for row in predictions]

            figure_path = figure_dir / f"{model_id}_{task}_confusion_matrix.png"
            render_confusion_matrix(
                y_true=y_true,
                y_pred=y_pred,
                labels=labels,
                title=f"{model_name} - {task}",
                output_path=figure_path,
            )

            summary_rows.append(
                {
                    "task": task,
                    "model_id": model_id,
                    "model_name": model_name,
                    "accuracy": metrics["accuracy"],
                    "macro_f1": metrics["macro_f1"],
                    "weighted_f1": metrics["weighted_f1"],
                    "removed_labels": json.dumps(metrics.get("removed_labels", {}), ensure_ascii=False),
                    "metrics_path": str(metrics_path),
                    "predictions_path": str(predictions_path),
                }
            )
            figure_rows.append(
                {
                    "task": task,
                    "model_id": model_id,
                    "model_name": model_name,
                    "figure_path": str(figure_path),
                }
            )

    write_summary_md = Path(args.summary_md)
    write_summary_report(write_summary_md, summary_rows, figure_rows)
    write_summary_csv(Path(args.summary_csv), summary_rows)

    print(f"Summary markdown: {args.summary_md}")
    print(f"Summary csv: {args.summary_csv}")
    print(f"Figure directory: {args.figure_dir}")


if __name__ == "__main__":
    main()
