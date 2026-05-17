"""Train English emotion models for the NLP MLOps pipeline.

Default production path: fine-tune `roberta-base` and log/register it in MLflow.
Classic TF-IDF is kept as a lightweight sanity-check mode.
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import logging
import math
import os
import time
from pathlib import Path
from typing import Any

import mlflow
import mlflow.pyfunc
import mlflow.sklearn
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("english-emotion-train")

DEFAULT_DATASET = os.getenv("DATASET_PATH", "/opt/airflow/dags/dataset/english_emotion_train.csv")
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.mlflow.svc:5000")
MLFLOW_EXPERIMENT = os.getenv("MLFLOW_EXPERIMENT", "english-emotion-mlops")
MLFLOW_MODEL_NAME = os.getenv("MLFLOW_MODEL_NAME", "english-emotion-roberta")
PROMOTE_TO_PRODUCTION = os.getenv("PROMOTE_TO_PRODUCTION", "false").lower() in {"1", "true", "yes", "on"}
OUTPUT_DIR = Path(os.getenv("TRAIN_OUTPUT_DIR", "/tmp/english-emotion-train"))


LABEL_TO_ID = {
    "anger": 0,
    "disgust": 1,
    "fear": 2,
    "joy": 3,
    "love": 4,
    "neutral": 5,
    "optimism": 6,
    "sadness": 7,
    "surprise": 8,
}
ID_TO_LABEL = {value: key for key, value in LABEL_TO_ID.items()}


class TransformerEmotionPyfunc(mlflow.pyfunc.PythonModel):
    """MLflow pyfunc wrapper around a Hugging Face sequence classifier."""

    def load_context(self, context: Any) -> None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        model_dir = context.artifacts["hf_model"]
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir)
        self.model.eval()
        self.torch = torch
        self.id_to_label = {int(k): v for k, v in json.loads(Path(model_dir, "id_to_label.json").read_text()).items()}

    def predict(self, context: Any, model_input: Any, params: dict | None = None) -> list[dict]:
        texts = extract_texts(model_input)
        with self.torch.no_grad():
            encoded = self.tokenizer(texts, truncation=True, padding=True, max_length=160, return_tensors="pt")
            logits = self.model(**encoded).logits
            probs = self.torch.softmax(logits, dim=-1).cpu().numpy()
        outputs = []
        for row in probs:
            idx = int(row.argmax())
            outputs.append(
                {
                    "label": self.id_to_label[idx],
                    "score": float(row[idx]),
                    "probabilities": {self.id_to_label[i]: float(value) for i, value in enumerate(row)},
                }
            )
        return outputs


def extract_texts(model_input: Any) -> list[str]:
    if isinstance(model_input, pd.DataFrame):
        if "text" in model_input.columns:
            return model_input["text"].astype(str).tolist()
        return model_input.iloc[:, 0].astype(str).tolist()
    if isinstance(model_input, pd.Series):
        return model_input.astype(str).tolist()
    if isinstance(model_input, list):
        if model_input and isinstance(model_input[0], dict):
            return [str(item.get("text", "")) for item in model_input]
        return [str(item) for item in model_input]
    return [str(model_input)]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dataset(path: str, max_samples: int = 0) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "cleaned_text" in df.columns:
        df["text"] = df["cleaned_text"].fillna(df.get("text", ""))
    if "text" not in df.columns or "label_name" not in df.columns:
        raise ValueError(f"Dataset must contain text/cleaned_text and label_name columns, got {list(df.columns)}")
    df = df.dropna(subset=["text", "label_name"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"] != ""]
    df = df[df["label_name"].isin(LABEL_TO_ID)].copy()
    df["label"] = df["label_name"].map(LABEL_TO_ID).astype(int)
    if "source_split" not in df.columns:
        df["source_split"] = "train"
    if max_samples and len(df) > max_samples:
        df = df.sample(max_samples, random_state=42).copy()
    log.info("Dataset rows=%d label_counts=%s", len(df), df["label_name"].value_counts().to_dict())
    return df


def split_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    train_df = df[df["source_split"] == "train"].copy()
    eval_df = df[df["source_split"].isin(["validation", "val", "test"])].copy()
    if train_df.empty or eval_df.empty:
        from sklearn.model_selection import train_test_split

        train_df, eval_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])
    return train_df.reset_index(drop=True), eval_df.reset_index(drop=True)


def compute_metrics(y_true: list[int], probabilities: np.ndarray) -> dict:
    y_pred = probabilities.argmax(axis=1)
    labels = sorted(set(y_true) | set(y_pred.tolist()))
    report = classification_report(
        y_true,
        y_pred,
        labels=labels,
        target_names=[ID_TO_LABEL[item] for item in labels],
        output_dict=True,
        zero_division=0,
    )
    per_class_f1 = {
        ID_TO_LABEL[item]: float(report[ID_TO_LABEL[item]]["f1-score"])
        for item in labels
        if ID_TO_LABEL[item] in report
    }
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "micro_f1": float(f1_score(y_true, y_pred, average="micro")),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted")),
        "per_class_f1": per_class_f1,
        "classification_report": report,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=list(range(len(LABEL_TO_ID)))).tolist(),
    }


def compute_class_weights(labels: list[int], num_labels: int) -> np.ndarray:
    counts = np.bincount(labels, minlength=num_labels).astype(np.float32)
    total = float(len(labels))
    weights = np.zeros(num_labels, dtype=np.float32)
    for idx, count in enumerate(counts):
        if count > 0:
            weights[idx] = total / (num_labels * count)
    return weights


def train_tfidf(train_df: pd.DataFrame, eval_df: pd.DataFrame, args: argparse.Namespace) -> tuple[Any, dict, Path]:
    model = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=50000, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]
    )
    model.fit(train_df["text"], train_df["label"])
    probabilities = model.predict_proba(eval_df["text"])
    metrics = compute_metrics(eval_df["label"].tolist(), probabilities)
    model_dir = OUTPUT_DIR / "tfidf_model"
    model_dir.mkdir(parents=True, exist_ok=True)
    return model, metrics, model_dir


def train_roberta(train_df: pd.DataFrame, eval_df: pd.DataFrame, args: argparse.Namespace) -> tuple[Path, dict]:
    import torch
    from torch.utils.data import Dataset
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments

    cuda_available = torch.cuda.is_available()
    if args.require_cuda and not cuda_available:
        raise RuntimeError("REQUIRE_CUDA=true but torch.cuda.is_available() is false. Install a CUDA-enabled torch build or check NVIDIA driver/WSL GPU.")
    if cuda_available:
        device_name = torch.cuda.get_device_name(0)
        log.info("CUDA available: device_count=%d active_device=%s", torch.cuda.device_count(), device_name)
        if args.tf32 and hasattr(torch.backends, "cuda"):
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            log.info("TF32 enabled for CUDA matmul/cuDNN")
    else:
        log.warning("CUDA is not available; RoBERTa training will run on CPU")
        if args.fp16:
            log.warning("Disabling fp16 because CUDA is not available")
            args.fp16 = False

    class EmotionDataset(Dataset):
        def __init__(self, texts: list[str], labels: list[int]) -> None:
            self.encodings = tokenizer(texts, truncation=True, padding=True, max_length=args.max_length)
            self.labels = labels

        def __len__(self) -> int:
            return len(self.labels)

        def __getitem__(self, idx: int) -> dict:
            item = {key: torch.tensor(value[idx]) for key, value in self.encodings.items()}
            item["labels"] = torch.tensor(self.labels[idx])
            return item

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=len(LABEL_TO_ID),
        id2label=ID_TO_LABEL,
        label2id=LABEL_TO_ID,
    )
    train_dataset = EmotionDataset(train_df["text"].tolist(), train_df["label"].tolist())
    eval_dataset = EmotionDataset(eval_df["text"].tolist(), eval_df["label"].tolist())
    class_weights = None
    if args.use_class_weights:
        class_weights = torch.tensor(
            compute_class_weights(train_df["label"].tolist(), len(LABEL_TO_ID)),
            dtype=torch.float32,
        )

    training_kwargs = {
        "output_dir": str(OUTPUT_DIR / "trainer"),
        "num_train_epochs": args.epochs,
        "per_device_train_batch_size": args.batch_size,
        "per_device_eval_batch_size": args.eval_batch_size,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "learning_rate": args.learning_rate,
        "weight_decay": 0.01,
        "logging_steps": 50,
        "save_strategy": "epoch",
        "load_best_model_at_end": True,
        "metric_for_best_model": "macro_f1",
        "greater_is_better": True,
        "report_to": [],
        "fp16": args.fp16,
    }
    training_arg_names = set(inspect.signature(TrainingArguments.__init__).parameters)
    if "eval_strategy" in training_arg_names:
        training_kwargs["eval_strategy"] = "epoch"
    else:
        training_kwargs["evaluation_strategy"] = "epoch"
    train_args = TrainingArguments(**training_kwargs)

    def trainer_metrics(pred: Any) -> dict:
        logits, labels = pred
        probs = torch.softmax(torch.tensor(logits), dim=-1).numpy()
        metrics = compute_metrics(labels.tolist(), probs)
        return {
            "accuracy": metrics["accuracy"],
            "micro_f1": metrics["micro_f1"],
            "macro_f1": metrics["macro_f1"],
            "weighted_f1": metrics["weighted_f1"],
        }

    class WeightedTrainer(Trainer):
        def __init__(self, *trainer_args: Any, class_weights: torch.Tensor | None = None, **trainer_kwargs: Any) -> None:
            super().__init__(*trainer_args, **trainer_kwargs)
            self.class_weights = class_weights

        def compute_loss(self, model: Any, inputs: dict, return_outputs: bool = False, num_items_in_batch: Any = None):
            labels = inputs.pop("labels")
            outputs = model(**inputs)
            logits = outputs.logits
            weight = self.class_weights.to(logits.device) if self.class_weights is not None else None
            loss_fct = torch.nn.CrossEntropyLoss(weight=weight)
            loss = loss_fct(logits.view(-1, self.model.config.num_labels), labels.view(-1))
            return (loss, outputs) if return_outputs else loss

    trainer = WeightedTrainer(
        model=model,
        args=train_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        compute_metrics=trainer_metrics,
        class_weights=class_weights,
    )
    trainer.train()
    predictions = trainer.predict(eval_dataset)
    probabilities = torch.softmax(torch.tensor(predictions.predictions), dim=-1).numpy()
    metrics = compute_metrics(eval_df["label"].tolist(), probabilities)
    if predictions.metrics.get("test_loss") is not None:
        metrics["eval_loss"] = float(predictions.metrics["test_loss"])

    hf_dir = OUTPUT_DIR / "hf_model"
    hf_dir.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(hf_dir))
    tokenizer.save_pretrained(str(hf_dir))
    (hf_dir / "id_to_label.json").write_text(json.dumps({str(k): v for k, v in ID_TO_LABEL.items()}, indent=2), encoding="utf-8")
    (hf_dir / "label_to_id.json").write_text(json.dumps(LABEL_TO_ID, indent=2), encoding="utf-8")
    return hf_dir, metrics


def finite_metrics(metrics: dict) -> dict:
    clean: dict[str, Any] = {}
    for key, value in metrics.items():
        if isinstance(value, float):
            clean[key] = value if math.isfinite(value) else None
        else:
            clean[key] = value
    return clean


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--model-family", choices=["roberta", "tfidf"], default=os.getenv("MODEL_FAMILY", "roberta"))
    parser.add_argument("--base-model", default=os.getenv("BASE_MODEL", "roberta-base"))
    parser.add_argument("--register", action="store_true")
    parser.add_argument("--promote-production", action="store_true", default=PROMOTE_TO_PRODUCTION)
    parser.add_argument("--max-samples", type=int, default=int(os.getenv("MAX_SAMPLES", "0")))
    parser.add_argument("--epochs", type=float, default=float(os.getenv("EPOCHS", "3")))
    parser.add_argument("--batch-size", type=int, default=int(os.getenv("BATCH_SIZE", "4")))
    parser.add_argument("--eval-batch-size", type=int, default=int(os.getenv("EVAL_BATCH_SIZE", "8")))
    parser.add_argument("--gradient-accumulation-steps", type=int, default=int(os.getenv("GRADIENT_ACCUMULATION_STEPS", "4")))
    parser.add_argument("--learning-rate", type=float, default=float(os.getenv("LEARNING_RATE", "2e-5")))
    parser.add_argument("--max-length", type=int, default=int(os.getenv("MAX_LENGTH", "160")))
    parser.add_argument("--fp16", action="store_true", default=os.getenv("FP16", "true").lower() == "true")
    parser.add_argument("--require-cuda", action="store_true", default=os.getenv("REQUIRE_CUDA", "false").lower() == "true")
    parser.add_argument("--tf32", action="store_true", default=os.getenv("TF32", "true").lower() == "true")
    parser.add_argument("--use-class-weights", action="store_true", default=os.getenv("USE_CLASS_WEIGHTS", "true").lower() == "true")
    parser.add_argument("--metrics-out", default=os.getenv("METRICS_OUT", str(OUTPUT_DIR / "metrics.json")))
    return parser.parse_args()


def promote_registered_model(run_id: str, model_name: str) -> str:
    client = mlflow.tracking.MlflowClient()
    versions = client.search_model_versions(f"name = '{model_name}' and run_id = '{run_id}'")
    if not versions:
        log.warning("No registered model version found for %s run_id=%s", model_name, run_id)
        return ""
    version = sorted(versions, key=lambda item: int(item.version))[-1]
    client.transition_model_version_stage(
        name=model_name,
        version=version.version,
        stage="Production",
        archive_existing_versions=True,
    )
    try:
        client.set_registered_model_alias(model_name, "production", version.version)
    except Exception as exc:
        log.warning("Could not set MLflow alias production: %s", exc)
    return str(version.version)


def main() -> None:
    args = parse_args()
    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise FileNotFoundError(dataset_path)

    user = os.getenv("MLFLOW_TRACKING_USERNAME")
    pw = os.getenv("MLFLOW_TRACKING_PASSWORD")
    if user and pw:
        os.environ["MLFLOW_TRACKING_USERNAME"] = user
        os.environ["MLFLOW_TRACKING_PASSWORD"] = pw
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)

    df = load_dataset(str(dataset_path), args.max_samples)
    train_df, eval_df = split_dataset(df)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dataset_sha = sha256_file(dataset_path)

    with mlflow.start_run(run_name=f"{args.model_family}-{int(time.time())}") as run:
        mlflow.log_params(
            {
                "model_family": args.model_family,
                "base_model": args.base_model,
                "dataset": str(dataset_path),
                "dataset_sha256": dataset_sha,
                "train_size": len(train_df),
                "eval_size": len(eval_df),
                "max_samples": args.max_samples,
                "use_class_weights": args.use_class_weights,
            }
        )

        if args.model_family == "tfidf":
            model, metrics, _ = train_tfidf(train_df, eval_df, args)
            if args.register:
                model_info = mlflow.sklearn.log_model(model, artifact_path="model", registered_model_name=MLFLOW_MODEL_NAME)
            else:
                model_info = mlflow.sklearn.log_model(model, artifact_path="model")
        else:
            hf_dir, metrics = train_roberta(train_df, eval_df, args)
            if args.register:
                model_info = mlflow.pyfunc.log_model(
                    artifact_path="model",
                    python_model=TransformerEmotionPyfunc(),
                    artifacts={"hf_model": str(hf_dir)},
                    registered_model_name=MLFLOW_MODEL_NAME,
                    pip_requirements=["transformers", "torch", "pandas", "numpy", "mlflow"],
                )
            else:
                model_info = mlflow.pyfunc.log_model(
                    artifact_path="model",
                    python_model=TransformerEmotionPyfunc(),
                    artifacts={"hf_model": str(hf_dir)},
                    pip_requirements=["transformers", "torch", "pandas", "numpy", "mlflow"],
                )
            mlflow.log_artifacts(str(hf_dir), artifact_path="hf_model")

        metrics = finite_metrics(metrics)
        flat_metrics = {key: value for key, value in metrics.items() if isinstance(value, (int, float)) and value is not None}
        mlflow.log_metrics(flat_metrics)
        mlflow.log_dict(metrics.get("classification_report", {}), "classification_report.json")
        mlflow.log_dict({"matrix": metrics.get("confusion_matrix", [])}, "confusion_matrix.json")
        mlflow.log_dict({"label_to_id": LABEL_TO_ID, "id_to_label": ID_TO_LABEL}, "label_map.json")

        metrics.update(
            {
                "run_id": run.info.run_id,
                "model_uri": getattr(model_info, "model_uri", ""),
                "model_name": MLFLOW_MODEL_NAME,
                "model_version": promote_registered_model(run.info.run_id, MLFLOW_MODEL_NAME) if args.register and args.promote_production else "",
                "dataset_path": str(dataset_path),
                "dataset_sha256": dataset_sha,
                "train_size": len(train_df),
                "eval_size": len(eval_df),
            }
        )
        metrics_out = Path(args.metrics_out)
        metrics_out.parent.mkdir(parents=True, exist_ok=True)
        metrics_out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
        mlflow.log_artifact(str(metrics_out), artifact_path="metrics")
        log.info("Done run_id=%s macro_f1=%.4f", run.info.run_id, float(metrics.get("macro_f1", 0.0)))
        log.info("Metrics written to %s", metrics_out)


if __name__ == "__main__":
    main()
