#!/usr/bin/env python3
"""Compare baseline metrics from Logistic Regression and LinearSVM reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


MODELS = (
    ("tfidf_lr", "reports/baselines"),
    ("tfidf_svm", "reports/baselines_svm"),
)
TASKS = ("sentiment", "user_need")


def load_metrics(model_name: str, report_dir: Path, task: str) -> dict | None:
    metrics_path = report_dir / f"{task}_metrics.json"
    if not metrics_path.exists():
        return None
    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    data["model_name"] = model_name
    data["metrics_path"] = str(metrics_path)
    return data


def best_model_name(items: list[dict], metric: str) -> str | None:
    if not items:
        return None
    return max(items, key=lambda item: item.get(metric, float("-inf")))["model_name"]


def write_report(path: Path, all_metrics: dict[str, list[dict]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write("# So sanh baseline co dien\n\n")

        for task, metrics_list in all_metrics.items():
            f.write(f"## Task: `{task}`\n\n")
            if not metrics_list:
                f.write("Chua co metric cho task nay.\n\n")
                continue

            best_macro = best_model_name(metrics_list, "macro_f1")
            f.write("| Model | Accuracy | Macro-F1 | Weighted-F1 | Notes |\n")
            f.write("|---|---:|---:|---:|---|\n")
            for item in metrics_list:
                note = []
                if item["model_name"] == best_macro:
                    note.append("best_macro_f1")
                if item.get("removed_labels"):
                    note.append(f"removed={item['removed_labels']}")
                notes = ", ".join(note)
                f.write(
                    f"| `{item['model_name']}` | {item['accuracy']:.4f} | "
                    f"{item['macro_f1']:.4f} | {item['weighted_f1']:.4f} | {notes} |\n"
                )

            f.write("\n")

        f.write("## Nhan xet nhanh\n\n")
        f.write("- Uu tien so sanh theo `macro_f1` khi du lieu lech lop.\n")
        f.write("- `accuracy` cao nhung `macro_f1` thap thuong cho thay model hoc tot lop lon hon lop nho.\n")
        f.write("- Khi dataset tang kich thuoc hoac duoc review ky hon, nen chay lai ca hai baseline de cap nhat bang so sanh.\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="reports/baselines/BAO_CAO_SO_SANH_BASELINE.md",
        help="Output comparison report path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    all_metrics: dict[str, list[dict]] = {}
    for task in TASKS:
        task_metrics: list[dict] = []
        for model_name, report_dir_str in MODELS:
            metrics = load_metrics(model_name, Path(report_dir_str), task)
            if metrics:
                task_metrics.append(metrics)
        all_metrics[task] = task_metrics

    write_report(Path(args.output), all_metrics)
    print(f"Comparison report: {args.output}")


if __name__ == "__main__":
    main()
