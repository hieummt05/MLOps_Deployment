#!/usr/bin/env python3
"""Push the current deployment prediction outputs into the local Evidently workspace."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.core.datasets import BinaryClassification, DataDefinition, Dataset, MulticlassClassification
from evidently.presets import ClassificationPreset
from evidently.ui.workspace import Workspace


CURRENT_SPECS = [
    {
        "task": "sentiment",
        "model_name": "tfidf_lr",
        "checkpoint": "google_play_gold_v3_progress",
        "predictions": "reports/benchmarks/google_play_gold_v3_progress/lr/sentiment_predictions.csv",
    },
    {
        "task": "user_need",
        "model_name": "tfidf_svm",
        "checkpoint": "google_play_gold_v5_sentiment500",
        "predictions": "reports/benchmarks/google_play_gold_v5_sentiment500/svm/user_need_predictions.csv",
    },
]


def get_or_create_project(workspace: Workspace, project_name: str, description: str):
    existing = workspace.search_project(project_name)
    if existing:
        return existing[0]
    return workspace.create_project(project_name, description=description)


def push_spec(root: Path, workspace: Workspace, workspace_path: Path, spec: dict) -> None:
    predictions_path = root / spec["predictions"]
    if not predictions_path.exists():
        print(f"skip {spec['task']}: missing predictions at {predictions_path}")
        return

    df = pd.read_csv(predictions_path)
    if df.empty:
        print(f"skip {spec['task']}: empty predictions")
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

    dataset = Dataset.from_pandas(
        current_df,
        data_definition=DataDefinition(
            text_columns=["text"],
            classification=[classification],
        ),
        metadata={
            "task": spec["task"],
            "model_name": spec["model_name"],
            "checkpoint": spec["checkpoint"],
            "deployment_stage": "current",
        },
        tags=["current", spec["task"], spec["model_name"], spec["checkpoint"]],
    )

    project = get_or_create_project(
        workspace,
        project_name=f"current-deployment-{spec['task']}",
        description=f"Current deployment monitoring for {spec['task']}",
    )

    report = Report(
        [ClassificationPreset()],
        metadata={
            "task": spec["task"],
            "model_name": spec["model_name"],
            "checkpoint": spec["checkpoint"],
        },
        model_id=f"{spec['model_name']}_{spec['checkpoint']}",
        batch_size=str(len(current_df)),
        tags=["current", spec["task"]],
    )
    snapshot = report.run(current_data=dataset, reference_data=None, name=f"current_{spec['task']}")
    workspace.add_run(project.id, snapshot, include_data=True, name=f"current_{spec['task']}")

    export_dir = workspace_path / "exported_inputs"
    export_dir.mkdir(parents=True, exist_ok=True)
    current_df.to_csv(export_dir / f"current_{spec['task']}_predictions.csv", index=False)
    print(f"pushed {spec['task']} to project {project.name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=".", help="Project root.")
    parser.add_argument(
        "--workspace",
        default="evidently_workspace",
        help="Local Evidently workspace path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(args.project_root).resolve()
    workspace_path = Path(args.workspace).resolve()
    workspace = Workspace.create(str(workspace_path))

    print(f"project_root={root}")
    print(f"workspace={workspace_path}")

    for spec in CURRENT_SPECS:
        push_spec(root, workspace, workspace_path, spec)


if __name__ == "__main__":
    main()
