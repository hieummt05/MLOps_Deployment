#!/usr/bin/env python3
"""Push prediction results into a local Evidently workspace."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.core.datasets import BinaryClassification, DataDefinition, Dataset, MulticlassClassification
from evidently.presets import ClassificationPreset
from evidently.ui.workspace import Workspace


RUN_SPECS = [
    {
        "model_name": "tfidf_lr",
        "task": "sentiment",
        "predictions": "reports/baselines/sentiment_predictions.csv",
    },
    {
        "model_name": "tfidf_lr",
        "task": "user_need",
        "predictions": "reports/baselines/user_need_predictions.csv",
    },
    {
        "model_name": "tfidf_svm",
        "task": "sentiment",
        "predictions": "reports/baselines_svm/sentiment_predictions.csv",
    },
    {
        "model_name": "tfidf_svm",
        "task": "user_need",
        "predictions": "reports/baselines_svm/user_need_predictions.csv",
    },
]


def get_or_create_project(workspace: Workspace, project_name: str, description: str):
    existing = workspace.search_project(project_name)
    if existing:
        return existing[0]
    return workspace.create_project(project_name, description=description)


def push_one_run(workspace: Workspace, root: Path, workspace_path: Path, spec: dict) -> None:
    predictions_path = root / spec["predictions"]
    if not predictions_path.exists():
        print(f"skip {spec['model_name']} {spec['task']}: missing predictions")
        return

    df = pd.read_csv(predictions_path)
    if df.empty:
        print(f"skip {spec['model_name']} {spec['task']}: empty predictions")
        return

    current_df = df.rename(columns={"true_label": "target", "pred_label": "prediction"})
    labels = sorted(set(current_df["target"].astype(str)).union(set(current_df["prediction"].astype(str))))
    if len(labels) <= 2:
        classification = BinaryClassification(
            name="default",
            target="target",
            prediction_labels="prediction",
            pos_label="positive" if "positive" in labels else labels[-1],
            labels={label: label for label in labels},
        )
    else:
        classification = MulticlassClassification(
            name="default",
            target="target",
            prediction_labels="prediction",
            labels={label: label for label in labels},
        )

    current_data = Dataset.from_pandas(
        current_df,
        data_definition=DataDefinition(
            text_columns=["text"],
            classification=[classification],
        ),
        metadata={"model_name": spec["model_name"], "task": spec["task"]},
        tags=[spec["model_name"], spec["task"]],
    )
    project_name = f"momo-{spec['task']}"
    project = get_or_create_project(
        workspace,
        project_name=project_name,
        description=f"Prediction monitoring for task {spec['task']}",
    )

    report = Report(
        [ClassificationPreset()],
        metadata={"model_name": spec["model_name"], "task": spec["task"]},
        tags=[spec["model_name"], spec["task"]],
        model_id=spec["model_name"],
        batch_size=str(len(current_df)),
    )
    snapshot = report.run(
        current_data=current_data,
        reference_data=None,
        name=f"{spec['model_name']}_{spec['task']}",
    )
    workspace.add_run(project.id, snapshot, include_data=True, name=f"{spec['model_name']}_{spec['task']}")

    copied_csv_dir = workspace_path / "exported_inputs"
    copied_csv_dir.mkdir(parents=True, exist_ok=True)
    current_df.to_csv(copied_csv_dir / f"{spec['model_name']}_{spec['task']}_predictions.csv", index=False)

    print(f"pushed {spec['model_name']} {spec['task']} to project {project.name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root containing reports/ directories.",
    )
    parser.add_argument(
        "--workspace",
        default="evidently_workspace",
        help="Local Evidently workspace path.",
    )
    parser.add_argument(
        "--model-name",
        action="append",
        default=[],
        help="Only push specific model_name values. Repeat this flag to include multiple models.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.project_root).resolve()
    workspace_path = Path(args.workspace).resolve()
    workspace = Workspace.create(str(workspace_path))

    print(f"project_root={root}")
    print(f"workspace={workspace_path}")

    selected_model_names = set(args.model_name)
    for spec in RUN_SPECS:
        if selected_model_names and spec["model_name"] not in selected_model_names:
            continue
        push_one_run(workspace, root, workspace_path, spec)


if __name__ == "__main__":
    main()
