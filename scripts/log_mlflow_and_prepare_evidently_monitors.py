#!/usr/bin/env python3
"""Log current model metrics to MLflow and prepare Evidently monitor inputs.

This script intentionally uses the running model-service API so the monitor
data follows the same model selection path as the frontend/backend.
"""

from __future__ import annotations

import csv
import json
import os
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import mlflow
from sklearn.metrics import accuracy_score, f1_score


ROOT = Path(__file__).resolve().parents[1]
WORKDIR = Path(os.environ.get("EMOTIONOPS_WORKDIR", "/mnt/d/Tailieumonhoc/Đồ án chuyên ngành - NT114.Q21"))
MODEL_URL = os.environ.get("MODEL_URL", "http://127.0.0.1:8001/predict")
MLFLOW_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
EXPERIMENT = os.environ.get("MLFLOW_EXPERIMENT", "emotionops-model-catalog")
CATALOG_PATH = ROOT / "deployment/current/model_catalog.json"
RELEASE_PATH = ROOT / "deployment/current/release.json"
REFERENCE_DATASET = ROOT / "deployment/current/artifacts/dataset/english_emotion_train.csv"
CURRENT_PREDICTIONS = WORKDIR / "emotionops_4_model_predictions.csv"
OUTPUT_DIR = WORKDIR / "emotionops_evidently_4_model_monitor"
LABELS = ["anger", "disgust", "fear", "joy", "love", "neutral", "optimism", "sadness", "surprise"]


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def predict(text: str, model_key: str) -> dict[str, Any]:
    payload = json.dumps({"text": text, "model_key": model_key}).encode("utf-8")
    request = urllib.request.Request(
        MODEL_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read().decode("utf-8"))


def balanced_reference_rows(limit_per_label: int = 8) -> list[dict[str, str]]:
    rows = read_csv(REFERENCE_DATASET)
    selected: list[dict[str, str]] = []
    counts: Counter[str] = Counter()
    for row in rows:
        label = row.get("label_name") or row.get("emotion") or row.get("label")
        text = row.get("text") or row.get("cleaned_text") or ""
        if label in LABELS and text.strip() and counts[label] < limit_per_label:
            selected.append({"text": text.strip(), "target": label})
            counts[label] += 1
        if all(counts[label] >= limit_per_label for label in LABELS):
            break
    return selected


def current_rows_by_model() -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in read_csv(CURRENT_PREDICTIONS):
        grouped[row["model_key"]].append(
            {
                "text": row["text"],
                "target": row["expected_label"],
                "prediction": row["predicted_label"],
                "score": float(row["score"]),
                "correct": str(row["correct"]).lower() == "true",
                "model_key": row["model_key"],
                "model_name": row["model_name"],
                "split": "current_test_case",
            }
        )
    return grouped


def log_model_catalog_to_mlflow(catalog: dict[str, Any], release: dict[str, Any]) -> list[str]:
    mlflow.set_tracking_uri(MLFLOW_URI)
    mlflow.set_experiment(EXPERIMENT)
    run_ids: list[str] = []
    current_model_uri = release.get("model_uri", "")
    current_release_id = release.get("release_id", "")

    for model in catalog.get("models", []):
        model_key = model["key"]
        metrics = model.get("metrics", {})
        with mlflow.start_run(run_name=f"{model_key}-current-catalog-metrics") as run:
            run_ids.append(run.info.run_id)
            mlflow.set_tags(
                {
                    "model_key": model_key,
                    "model_display_name": model.get("display_name", model_key),
                    "model_family": model.get("family", ""),
                    "registered_model_name": model.get("registered_model_name", ""),
                    "release_id": current_release_id,
                    "is_default_model": str(model_key == catalog.get("default_model_key")).lower(),
                    "is_current_production": str(model.get("model_uri") == current_model_uri or model_key == "roberta").lower(),
                    "source": "deployment/current/model_catalog.json",
                }
            )
            mlflow.log_params(
                {
                    "model_key": model_key,
                    "display_name": model.get("display_name", model_key),
                    "family": model.get("family", ""),
                    "artifact_path": model.get("artifact_path", ""),
                    "train_size": int(model.get("train_size", 0) or 0),
                    "eval_size": int(model.get("eval_size", 0) or 0),
                    "model_uri": model.get("model_uri", ""),
                    "model_version": str(model.get("model_version", "")),
                }
            )
            for name, value in metrics.items():
                if isinstance(value, (int, float)):
                    mlflow.log_metric(name, float(value))
            per_class = (release.get("metrics") or {}).get("per_class_f1") or {}
            if model_key == "roberta":
                for label, value in per_class.items():
                    mlflow.log_metric(f"per_class_f1__{label}", float(value))
                if "eval_loss" in release.get("metrics", {}):
                    mlflow.log_metric("eval_loss", float(release["metrics"]["eval_loss"]))
    return run_ids


def build_monitor_inputs(catalog: dict[str, Any]) -> dict[str, Any]:
    reference_seed = balanced_reference_rows()
    grouped_current = current_rows_by_model()
    model_summaries: dict[str, dict[str, Any]] = {}
    fields = ["text", "target", "prediction", "score", "correct", "model_key", "model_name", "split"]

    for model in catalog.get("models", []):
        model_key = model["key"]
        model_name = model.get("display_name", model_key)

        ref_rows: list[dict[str, Any]] = []
        for row in reference_seed:
            result = predict(row["text"], model_key)
            prediction = str(result.get("label", "unknown"))
            score = float(result.get("score") or 0.0)
            ref_rows.append(
                {
                    "text": row["text"],
                    "target": row["target"],
                    "prediction": prediction,
                    "score": score,
                    "correct": row["target"] == prediction,
                    "model_key": model_key,
                    "model_name": model_name,
                    "split": "reference_sample",
                }
            )

        cur_rows = grouped_current.get(model_key, [])
        write_csv(OUTPUT_DIR / "inputs" / f"reference_{model_key}.csv", ref_rows, fields)
        write_csv(OUTPUT_DIR / "inputs" / f"current_{model_key}.csv", cur_rows, fields)

        y_true = [row["target"] for row in cur_rows]
        y_pred = [row["prediction"] for row in cur_rows]
        model_summaries[model_key] = {
            "model_name": model_name,
            "reference_rows": len(ref_rows),
            "current_rows": len(cur_rows),
            "current_accuracy": accuracy_score(y_true, y_pred) if y_true else 0.0,
            "current_macro_f1": f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0) if y_true else 0.0,
        }

    summary_path = OUTPUT_DIR / "monitor_input_summary.json"
    summary_path.write_text(json.dumps(model_summaries, indent=2, ensure_ascii=False), encoding="utf-8")
    return model_summaries


def write_report(catalog: dict[str, Any], mlflow_run_ids: list[str], monitor_summary: dict[str, Any]) -> Path:
    report_path = OUTPUT_DIR / "README.md"
    lines = [
        "# EmotionOps MLflow + Evidently Monitor Run",
        "",
        f"- Generated at: `{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}`",
        f"- MLflow tracking URI: `{MLFLOW_URI}`",
        f"- MLflow experiment: `{EXPERIMENT}`",
        f"- Model-service endpoint: `{MODEL_URL}`",
        f"- Current predictions source: `{CURRENT_PREDICTIONS}`",
        "",
        "## MLflow Runs",
        "",
    ]
    for run_id in mlflow_run_ids:
        lines.append(f"- `{run_id}`")
    lines.extend(
        [
            "",
            "## Evidently Monitor Inputs",
            "",
            "| Model | Reference rows | Current rows | Current accuracy | Current macro-F1 |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for model in catalog.get("models", []):
        item = monitor_summary.get(model["key"], {})
        lines.append(
            f"| `{model['key']}` - {model.get('display_name', model['key'])} | "
            f"{item.get('reference_rows', 0)} | {item.get('current_rows', 0)} | "
            f"{item.get('current_accuracy', 0):.4f} | {item.get('current_macro_f1', 0):.4f} |"
        )
    lines.extend(
        [
            "",
            "Next step writes these inputs to Evidently workspace `/workspace` in the `evidently-ui` pod.",
            "",
        ]
    )
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path


def main() -> None:
    if not CURRENT_PREDICTIONS.exists():
        raise FileNotFoundError(f"Missing current prediction CSV: {CURRENT_PREDICTIONS}")
    catalog = read_json(CATALOG_PATH)
    release = read_json(RELEASE_PATH)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    mlflow_run_ids = log_model_catalog_to_mlflow(catalog, release)
    monitor_summary = build_monitor_inputs(catalog)
    report = write_report(catalog, mlflow_run_ids, monitor_summary)
    print(f"MLflow runs: {', '.join(mlflow_run_ids)}")
    print(f"Monitor inputs: {OUTPUT_DIR / 'inputs'}")
    print(f"Run report: {report}")


if __name__ == "__main__":
    main()
