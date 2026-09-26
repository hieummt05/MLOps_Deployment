import os
import re
import pandas as pd
import numpy as np
import requests
import io
import time
import argparse
import psutil
import gc
from pymongo import MongoClient

# MLflow & Scikit-learn
import mlflow
import mlflow.sklearn
import mlflow.pytorch
from mlflow.tracking import MlflowClient
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import ComplementNB
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, f1_score, classification_report
import lightgbm as lgb

from calibration import (
    ProbabilityCalibratedClassifier,
    fit_log_probability_calibrator,
    fit_temperature,
    probability_report,
    select_risk_threshold,
)

# PyTorch & HuggingFace
import torch
from torch.utils.data import DataLoader, TensorDataset, RandomSampler, SequentialSampler
from torch.optim import AdamW
from transformers import AutoTokenizer, AutoModelForSequenceClassification, get_linear_schedule_with_warmup

# --- CONFIGURATION ---
parser = argparse.ArgumentParser(description="Professional 5-Tier Sentiment Training")
parser.add_argument("--tier", type=str, default=os.getenv("MODEL_TIER", "basic"), choices=["basic", "standard", "pro", "premium", "vip"])
parser.add_argument("--project_id", type=str, default=os.getenv("PROJECT_ID", "default"))
parser.add_argument("--data_source", type=str, default=os.getenv("DATA_SOURCE", "mongodb"))
parser.add_argument("--epochs", type=int, default=3, help="Epochs for VIP tier")
args = parser.parse_args()

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.ntdevopsmlflow.io.vn")
DAGSHUB_USERNAME = "davidmoi2135"
DAGSHUB_TOKEN = os.getenv("DAGSHUB_TOKEN")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongodb:27017")
# Paper-experiment overrides (all optional):
#   SAMPLE_LIMIT - force the same training-sample budget for every tier
#   TEST_SOURCE  - path/URL of the frozen shared test set; when set, the model
#                  trains on ALL prepared rows and is evaluated on this set
#                  instead of an internal 80/20 split
#   CALIB_SOURCE - independent labeled split used only for probability
#                  calibration and risk-threshold selection (Pro/Premium)
#   KEEP_ALIVE   - "1" keeps the pod alive 1h after finishing (debug only)
SAMPLE_LIMIT = os.getenv("SAMPLE_LIMIT")
TEST_SOURCE = os.getenv("TEST_SOURCE")
CALIB_SOURCE = os.getenv("CALIB_SOURCE")
KEEP_ALIVE = os.getenv("KEEP_ALIVE", "0") == "1"
CALIBRATION_FRACTION = float(os.getenv("CALIBRATION_FRACTION", "0.15"))
HIGH_CONFIDENCE_THRESHOLD = float(os.getenv("HIGH_CONFIDENCE_THRESHOLD", "0.80"))
TARGET_ACCEPTED_ACCURACY = float(os.getenv("TARGET_ACCEPTED_ACCURACY", "0.97"))
CALIBRATION_BINS = int(os.getenv("CALIBRATION_BINS", "15"))
TRAIN_CPU_THREADS = int(os.getenv("TRAIN_CPU_THREADS", "2"))

if not 0.0 < CALIBRATION_FRACTION < 0.5:
    raise ValueError("CALIBRATION_FRACTION must be between 0 and 0.5")
if not 0.0 < HIGH_CONFIDENCE_THRESHOLD < 1.0:
    raise ValueError("HIGH_CONFIDENCE_THRESHOLD must be between 0 and 1")
if not 0.5 < TARGET_ACCEPTED_ACCURACY <= 1.0:
    raise ValueError("TARGET_ACCEPTED_ACCURACY must be in (0.5, 1.0]")


def load_csv(source):
    """Load a CSV from a local path or an HTTP(S) URL."""
    if os.path.exists(source):
        return pd.read_csv(source)
    response = requests.get(source, auth=(DAGSHUB_USERNAME, DAGSHUB_TOKEN), timeout=60)
    response.raise_for_status()
    return pd.read_csv(io.StringIO(response.text))


def load_labeled_split(source, split_name):
    """Load, validate, clean, and deduplicate a labeled text split."""
    frame = load_csv(source)
    required = {"text", "sentiment"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"{split_name} is missing columns: {sorted(missing)}")
    frame = frame[frame["sentiment"].isin(["positive", "negative", "neutral"])].copy()
    frame["clean_text"] = frame["text"].apply(clean_text)
    frame = frame[frame["clean_text"] != ""]
    frame = frame.drop_duplicates(subset=["clean_text"], keep="first")
    if frame.empty:
        raise ValueError(f"{split_name} contains no usable labeled rows")
    return frame


def _finite_metrics(prefix, report):
    """Convert a probability report into MLflow-safe scalar metrics."""
    result = {}
    for name, value in report.items():
        if np.isfinite(value):
            result[f"{prefix}_{name}"] = float(value)
    return result


def peak_ram_mb():
    """Peak memory of the container (cgroup v2), falling back to process peak RSS."""
    try:
        with open("/sys/fs/cgroup/memory.peak") as f:
            return int(f.read().strip()) / (1024 * 1024)
    except Exception:
        pass
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except Exception:
        return psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

def clean_text(text):
    if not isinstance(text, str): return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\S+|https\S+", '', text, flags=re.MULTILINE)
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    return re.sub(r'\s+', ' ', text).strip()

def get_and_prepare_data():
    client = MongoClient(MONGO_URL)
    db = client["sentiment_db"]

    # 1. Load Data
    if os.path.exists(args.data_source) or args.data_source.startswith("http"):
        df = load_csv(args.data_source)
    else:
        df_train = pd.DataFrame(list(db["training_datasets"].find({})))
        df_log = pd.DataFrame(list(db["predictions_log"].find({"sentiment_corrected": {"$exists": True}})))
        df = pd.concat([df_train, df_log], ignore_index=True)

    if df.empty:
        fallback_url = "https://dagshub.com/davidmoi2135/Spotify-Sentiment-MLOps/raw/main/model/dataset/sentiment_dataset_150k.csv"
        df = pd.read_csv(io.StringIO(requests.get(fallback_url).text))

    # 2. Process
    # Prefer the HITL-corrected label when present; treat NaN/None as missing
    # (NaN is truthy in Python, so a plain `or` would wrongly pick NaN for
    # uncorrected training rows once the predictions_log column is merged).
    def _pick_sentiment(x):
        corrected = x.get('sentiment_corrected')
        if pd.isna(corrected):
            corrected = None
        return str(corrected or x.get('sentiment', 'neutral')).lower()
    df['sentiment'] = df.apply(_pick_sentiment, axis=1)
    df = df[df['sentiment'].isin(["positive", "negative", "neutral"])]
    df['clean_text'] = df['text'].apply(clean_text)

    # --- PHÂN CẤP DỮ LIỆU (ROWS) THEO YÊU CẦU ---
    if args.tier == "basic": LIMIT = 5000
    elif args.tier == "standard": LIMIT = 15000
    elif args.tier == "pro": LIMIT = 15000
    elif args.tier == "premium": LIMIT = 25000 # Hạ xuống 25k cho ổn định RAM
    else: LIMIT = 5000 # VIP lùi về 5k cho nhanh và an toàn

    if SAMPLE_LIMIT:  # equal-sample-size mode for the paper experiments
        LIMIT = int(SAMPLE_LIMIT)
        print(f"⚖️ SAMPLE_LIMIT override: every tier trains on {LIMIT} rows", flush=True)

    if len(df) > LIMIT:
        print(f"⚠️ {args.tier.upper()} Tier: Sampling {LIMIT} rows...", flush=True)
        df = df.groupby('sentiment', group_keys=False).apply(lambda x: x.sample(min(len(x), LIMIT // 3), random_state=42))

    # Shuffle ALWAYS
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    print(f"✅ Data preparation complete. Final Size: {len(df)}", flush=True)

    return df

def train_and_deploy():
    model_name = f"Sentiment_{args.tier.capitalize()}_Model"
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(f"Sentiment_Analysis_{args.tier.capitalize()}")

    df = get_and_prepare_data()
    needs_calibration = args.tier in {"pro", "premium"}
    df_calib = None
    calibration_source_name = "not-used"

    if needs_calibration and CALIB_SOURCE:
        df_calib = load_labeled_split(CALIB_SOURCE, "calibration split")
        calibration_source_name = CALIB_SOURCE
        calibration_texts = set(df_calib["clean_text"])
        before = len(df)
        df = df[~df["clean_text"].isin(calibration_texts)].copy()
        if before != len(df):
            print(
                f"🛡️ Removed {before - len(df)} training rows overlapping "
                "the external calibration split",
                flush=True,
            )

    if TEST_SOURCE:
        # Frozen shared test set: train on ALL prepared rows, evaluate on the
        # fixed set every tier shares (paper Table 2 methodology).
        df_test = load_labeled_split(TEST_SOURCE, "test split")
        if df_calib is not None:
            overlap = set(df_test["clean_text"]).intersection(df_calib["clean_text"])
            if overlap:
                raise ValueError(
                    f"CALIB_SOURCE and TEST_SOURCE overlap on {len(overlap)} cleaned texts"
                )
        n_before = len(df)
        df = df[~df['clean_text'].isin(set(df_test['clean_text']))]
        if n_before - len(df):
            print(f"🛡️ Removed {n_before - len(df)} training rows overlapping the test set", flush=True)
        X_train, y_train = df['clean_text'].values, df['sentiment'].values
        X_test, y_test = df_test['clean_text'].values, df_test['sentiment'].values
        print(f"🧪 Frozen test set: train={len(X_train)} | test={len(X_test)}", flush=True)
    else:
        X_train, X_test, y_train, y_test = train_test_split(df['clean_text'].values, df['sentiment'].values, test_size=0.2, random_state=42, stratify=df['sentiment'])

    if needs_calibration:
        if df_calib is not None:
            X_calib = df_calib["clean_text"].values
            y_calib = df_calib["sentiment"].values
        else:
            # The calibration labels must not be used to fit the model.  An
            # explicit CALIB_SOURCE is preferred; this fallback reserves a
            # stratified holdout from the training pool.
            X_train, X_calib, y_train, y_calib = train_test_split(
                X_train,
                y_train,
                test_size=CALIBRATION_FRACTION,
                random_state=43,
                stratify=y_train,
            )
            calibration_source_name = f"training-holdout:{CALIBRATION_FRACTION:.2f}"
        print(
            f"🎯 Independent calibration set: train={len(X_train)} | "
            f"calib={len(X_calib)} | test={len(X_test)}",
            flush=True,
        )
    else:
        X_calib, y_calib = None, None

    label_map = {"negative": 0, "neutral": 1, "positive": 2}
    y_train_num = np.array([label_map[label] for label in y_train])
    y_test_num = np.array([label_map[label] for label in y_test])
    y_calib_num = (
        np.array([label_map[label] for label in y_calib])
        if y_calib is not None
        else None
    )

    t_start = time.time()
    calibration_seconds = 0.0
    calibration_method = "none"
    temperature_value = 1.0
    recommended_threshold = HIGH_CONFIDENCE_THRESHOLD
    recommended_coverage = float("nan")
    recommended_accuracy = float("nan")
    raw_probability_metrics = {}
    calibrated_probability_metrics = {}
    training_params = {}

    with mlflow.start_run():
        if args.tier == "vip":
            print("💎 VIP Tier: Deep Fine-tuning with Memory Optimization...", flush=True)
            model_ckpt = "distilbert-base-uncased"
            tokenizer = AutoTokenizer.from_pretrained(model_ckpt)
            train_enc = tokenizer(list(X_train), truncation=True, padding=True, max_length=128, return_tensors="pt")
            test_enc = tokenizer(list(X_test), truncation=True, padding=True, max_length=128, return_tensors="pt")
            train_dataset = TensorDataset(train_enc['input_ids'], train_enc['attention_mask'], torch.tensor(y_train_num))
            test_dataset = TensorDataset(test_enc['input_ids'], test_enc['attention_mask'], torch.tensor(y_test_num))
            train_loader = DataLoader(train_dataset, sampler=RandomSampler(train_dataset), batch_size=16)
            test_loader = DataLoader(test_dataset, sampler=SequentialSampler(test_dataset), batch_size=16)

            model = AutoModelForSequenceClassification.from_pretrained(model_ckpt, num_labels=3)
            for param in model.distilbert.parameters(): param.requires_grad = False
            for i in [4, 5]:
                for param in model.distilbert.transformer.layer[i].parameters(): param.requires_grad = True

            model.to("cpu")
            optimizer = AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=5e-5)
            epochs = 3 # Giảm xuống 3 epoch cho an toàn RAM/Thời gian
            total_steps = len(train_loader) * epochs

            print(f"🎬 Starting Training Loop ({total_steps} total steps)...", flush=True)
            t_fit = time.time()
            global_step = 0
            for epoch in range(epochs):
                model.train()
                for b in train_loader:
                    global_step += 1
                    optimizer.zero_grad()
                    loss = model(b[0], attention_mask=b[1], labels=b[2]).loss
                    loss.backward(); optimizer.step()
                    if global_step % 10 == 0:
                        print(f"   🔹 Epoch {epoch+1}/{epochs} | Step {global_step}/{total_steps} | Loss: {loss.item():.4f}", flush=True)

                # Giải phóng RAM sau mỗi epoch
                gc.collect()

            fit_seconds = time.time() - t_fit
            print("🧪 Training complete. Starting evaluation on test split...", flush=True)
            model.eval(); preds = []
            with torch.no_grad():
                for b in test_loader:
                    logits = model(b[0], attention_mask=b[1]).logits
                    preds.append(np.argmax(logits.numpy(), axis=1))
            preds_labels = np.concatenate(preds)
            acc = accuracy_score(y_test_num, preds_labels)
            f1 = f1_score(y_test_num, preds_labels, average='macro')
            mlflow.pytorch.log_model(model, "model", registered_model_name=model_name)

        else:
            # --- CLASSIC TIERS ---
            if args.tier == "basic":
                n_feat, ngrams = 1500, (1, 1)
            elif args.tier == "standard":
                n_feat, ngrams = 3900, (1, 2)
            elif args.tier == "pro":
                n_feat, ngrams = 4000, (1, 2)
            else:
                n_feat, ngrams = 20000, (1, 2)

            vectorizer_args = {
                "max_features": n_feat,
                "ngram_range": ngrams,
                "sublinear_tf": True,
            }
            t_fit = time.time()

            if args.tier == "basic":
                clf = ComplementNB(alpha=0.5)
                pipeline = Pipeline([
                    ("tfidf", TfidfVectorizer(**vectorizer_args)),
                    ("clf", clf),
                ])
                pipeline.fit(X_train, y_train_num)
                training_params = {"alpha": 0.5}

            elif args.tier == "standard":
                clf = LogisticRegression(C=10.0, max_iter=1000)
                pipeline = Pipeline([
                    ("tfidf", TfidfVectorizer(**vectorizer_args)),
                    ("clf", clf),
                ])
                pipeline.fit(X_train, y_train_num)
                training_params = {"C": 10.0, "max_iter": 1000}

            elif args.tier == "pro":
                # LightGBM grows trees leaf-wise, so first determine a safe tree
                # count with early stopping on an internal validation split.
                X_lgb_fit, X_lgb_stop, y_lgb_fit, y_lgb_stop = train_test_split(
                    X_train,
                    y_train_num,
                    test_size=0.15,
                    random_state=44,
                    stratify=y_train_num,
                )
                probe_vectorizer = TfidfVectorizer(**vectorizer_args)
                X_lgb_fit_vec = probe_vectorizer.fit_transform(X_lgb_fit)
                X_lgb_stop_vec = probe_vectorizer.transform(X_lgb_stop)
                lgbm_params = {
                    "learning_rate": 0.03,
                    "num_leaves": 31,
                    "max_depth": 8,
                    "min_child_samples": 40,
                    "subsample": 0.80,
                    "subsample_freq": 1,
                    "colsample_bytree": 0.80,
                    "reg_alpha": 0.10,
                    "reg_lambda": 1.00,
                    "class_weight": "balanced",
                    "random_state": 42,
                    "n_jobs": TRAIN_CPU_THREADS,
                    "verbose": -1,
                }
                probe_clf = lgb.LGBMClassifier(n_estimators=1000, **lgbm_params)
                probe_clf.fit(
                    X_lgb_fit_vec,
                    y_lgb_fit,
                    eval_set=[(X_lgb_stop_vec, y_lgb_stop)],
                    eval_metric="multi_logloss",
                    callbacks=[
                        lgb.early_stopping(stopping_rounds=50, verbose=True),
                        lgb.log_evaluation(period=25),
                    ],
                )
                best_iteration = int(probe_clf.best_iteration_ or 100)
                print(
                    f"🌳 LightGBM early stopping selected {best_iteration} trees",
                    flush=True,
                )

                # Refit with the selected tree count on the complete model-fit
                # pool; the external calibration set remains untouched.
                tfidf = TfidfVectorizer(**vectorizer_args)
                X_train_vec = tfidf.fit_transform(X_train)
                clf = lgb.LGBMClassifier(
                    n_estimators=best_iteration, **lgbm_params
                )
                clf.fit(X_train_vec, y_train_num)
                pipeline = Pipeline([("tfidf", tfidf), ("clf", clf)])
                training_params = {
                    **lgbm_params,
                    "n_estimators": best_iteration,
                    "early_stopping_rounds": 50,
                }
                del (
                    probe_vectorizer,
                    X_lgb_fit_vec,
                    X_lgb_stop_vec,
                    probe_clf,
                    X_train_vec,
                )
                gc.collect()

            else:
                # A smaller, regularized MLP with early stopping reduces both
                # overfitting and the severe confidence saturation of the old
                # (256, 128), max_iter=500 configuration.
                clf = MLPClassifier(
                    hidden_layer_sizes=(128, 64),
                    alpha=1e-3,
                    learning_rate_init=1e-3,
                    batch_size=128,
                    max_iter=300,
                    early_stopping=True,
                    validation_fraction=0.15,
                    n_iter_no_change=15,
                    random_state=42,
                )
                pipeline = Pipeline([
                    ("tfidf", TfidfVectorizer(**vectorizer_args)),
                    ("clf", clf),
                ])
                pipeline.fit(X_train, y_train_num)
                training_params = {
                    "hidden_layers": "128,64",
                    "alpha": 1e-3,
                    "learning_rate_init": 1e-3,
                    "batch_size": 128,
                    "max_iter": 300,
                    "early_stopping": True,
                    "validation_fraction": 0.15,
                    "n_iter_no_change": 15,
                    "epochs_run": int(clf.n_iter_),
                }
                print(
                    f"🧠 MLP early stopping finished after {clf.n_iter_} epochs",
                    flush=True,
                )

            fit_seconds = time.time() - t_fit
            deployed_model = pipeline

            if needs_calibration:
                calibration_started = time.time()
                classes = np.asarray(pipeline.classes_)
                raw_calib_probabilities = pipeline.predict_proba(X_calib)
                raw_calib_report = probability_report(
                    y_calib_num,
                    raw_calib_probabilities,
                    classes,
                    threshold=HIGH_CONFIDENCE_THRESHOLD,
                    n_bins=CALIBRATION_BINS,
                )

                if args.tier == "premium":
                    temperature_value = fit_temperature(
                        raw_calib_probabilities, y_calib_num, classes
                    )
                    deployed_model = ProbabilityCalibratedClassifier(
                        pipeline,
                        method="temperature",
                        temperature=temperature_value,
                    )
                    calibration_method = "temperature"
                else:
                    calibrator = fit_log_probability_calibrator(
                        raw_calib_probabilities,
                        y_calib_num,
                        regularization=1.0,
                    )
                    candidate = ProbabilityCalibratedClassifier(
                        pipeline,
                        method="dirichlet",
                        calibrator=calibrator,
                    )
                    candidate_probabilities = candidate.predict_proba(X_calib)
                    candidate_report = probability_report(
                        y_calib_num,
                        candidate_probabilities,
                        classes,
                        threshold=HIGH_CONFIDENCE_THRESHOLD,
                        n_bins=CALIBRATION_BINS,
                    )
                    # Do not accept a calibrator that improves NLL by changing
                    # too many labels.  Temperature scaling is the safe fallback
                    # because it preserves the original argmax.
                    if (
                        candidate_report["nll"] <= raw_calib_report["nll"] + 1e-9
                        and candidate_report["accuracy"]
                        >= raw_calib_report["accuracy"] - 0.005
                    ):
                        deployed_model = candidate
                        calibration_method = "dirichlet"
                    else:
                        temperature_value = fit_temperature(
                            raw_calib_probabilities, y_calib_num, classes
                        )
                        deployed_model = ProbabilityCalibratedClassifier(
                            pipeline,
                            method="temperature",
                            temperature=temperature_value,
                        )
                        calibration_method = "temperature-fallback"

                calibrated_calib_probabilities = deployed_model.predict_proba(X_calib)
                calibrated_calib_report = probability_report(
                    y_calib_num,
                    calibrated_calib_probabilities,
                    classes,
                    threshold=HIGH_CONFIDENCE_THRESHOLD,
                    n_bins=CALIBRATION_BINS,
                )
                if calibrated_calib_report["nll"] > raw_calib_report["nll"] + 1e-9:
                    raise RuntimeError("calibration increased calibration-set NLL")

                (
                    recommended_threshold,
                    recommended_coverage,
                    recommended_accuracy,
                ) = select_risk_threshold(
                    y_calib_num,
                    calibrated_calib_probabilities,
                    classes,
                    target_accuracy=TARGET_ACCEPTED_ACCURACY,
                )
                calibration_seconds = time.time() - calibration_started
                print(
                    f"🎯 Calibration={calibration_method} | "
                    f"ECE {raw_calib_report['ece']:.4f} -> "
                    f"{calibrated_calib_report['ece']:.4f} | "
                    f"NLL {raw_calib_report['nll']:.4f} -> "
                    f"{calibrated_calib_report['nll']:.4f}",
                    flush=True,
                )
                if np.isfinite(recommended_accuracy):
                    print(
                        f"🚦 Recommended threshold={recommended_threshold:.3f} | "
                        f"coverage={recommended_coverage:.3f} | "
                        f"accepted_accuracy={recommended_accuracy:.3f}",
                        flush=True,
                    )
                else:
                    print(
                        f"⚠️ No threshold retained enough samples at "
                        f"target accuracy {TARGET_ACCEPTED_ACCURACY:.3f}",
                        flush=True,
                    )

            raw_test_probabilities = pipeline.predict_proba(X_test)
            calibrated_test_probabilities = deployed_model.predict_proba(X_test)
            raw_probability_metrics = probability_report(
                y_test_num,
                raw_test_probabilities,
                pipeline.classes_,
                threshold=HIGH_CONFIDENCE_THRESHOLD,
                n_bins=CALIBRATION_BINS,
            )
            calibrated_probability_metrics = probability_report(
                y_test_num,
                calibrated_test_probabilities,
                deployed_model.classes_,
                threshold=HIGH_CONFIDENCE_THRESHOLD,
                n_bins=CALIBRATION_BINS,
            )
            preds_labels = deployed_model.predict(X_test)

            log_model_kwargs = {}
            if needs_calibration:
                log_model_kwargs["code_paths"] = [
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration.py")
                ]
            mlflow.sklearn.log_model(
                deployed_model,
                "model",
                registered_model_name=model_name,
                **log_model_kwargs,
            )

        # Metrics Final
        acc = accuracy_score(y_test_num, preds_labels)
        f1_macro = f1_score(y_test_num, preds_labels, average='macro')
        report = classification_report(y_test_num, preds_labels, output_dict=True)
        f1_neg, f1_neu, f1_pos = report.get('0', {}).get('f1-score', 0), report.get('1', {}).get('f1-score', 0), report.get('2', {}).get('f1-score', 0)

        # --- FINAL SUMMARY REPORT ---
        total_seconds = time.time() - t_start
        speed = len(X_train) / fit_seconds if fit_seconds > 0 else 0
        ram_peak = peak_ram_mb()
        ram_now = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
        print("\n" + "="*90, flush=True)
        print(f"📊 FINAL SUMMARY REPORT FOR TIER: {args.tier.upper()}", flush=True)
        print("-" * 90, flush=True)
        print(f"OVERALL   | Accuracy: {acc:.4f} | Macro-F1: {f1_macro:.4f}", flush=True)
        print("-" * 90, flush=True)
        print(f"PER-CLASS | F1-Negative: {f1_neg:.4f} | F1-Neutral: {f1_neu:.4f} | F1-Positive: {f1_pos:.4f}", flush=True)
        print("-" * 90, flush=True)
        if raw_probability_metrics:
            print(
                f"CALIBRATION | Method: {calibration_method} | "
                f"ECE: {raw_probability_metrics['ece']:.4f} -> "
                f"{calibrated_probability_metrics['ece']:.4f} | "
                f"NLL: {raw_probability_metrics['nll']:.4f} -> "
                f"{calibrated_probability_metrics['nll']:.4f}",
                flush=True,
            )
            print(
                f"CONFIDENCE  | Errors at c>={HIGH_CONFIDENCE_THRESHOLD:.2f}: "
                f"{int(raw_probability_metrics['high_confidence_errors'])} -> "
                f"{int(calibrated_probability_metrics['high_confidence_errors'])} | "
                f"Accepted acc.: "
                f"{calibrated_probability_metrics['accepted_accuracy']:.4f} | "
                f"Coverage: {calibrated_probability_metrics['accepted_coverage']:.4f}",
                flush=True,
            )
            print("-" * 90, flush=True)
        print(
            f"TIMING    | Fit: {fit_seconds:.2f}s | Calibration: "
            f"{calibration_seconds:.2f}s | Total (incl. setup+eval): "
            f"{total_seconds:.2f}s | Speed: {speed:.1f} samples/s",
            flush=True,
        )
        print("-" * 90, flush=True)
        print(f"RESOURCES | Train rows: {len(X_train):<8} | Features: {n_feat if args.tier != 'vip' else 'BERT':<10} | RAM peak: {ram_peak:.1f}MB (now {ram_now:.1f}MB)", flush=True)
        print("="*90 + "\n", flush=True)
        metric_payload = {
            "accuracy": acc,
            "f1_macro": f1_macro,
            "f1_neg": f1_neg,
            "f1_neu": f1_neu,
            "f1_pos": f1_pos,
            "fit_seconds": round(fit_seconds, 2),
            "calibration_seconds": round(calibration_seconds, 2),
            "total_seconds": round(total_seconds, 2),
            "samples_per_second": round(speed, 1),
            "peak_ram_mb": round(ram_peak, 1),
            "n_train": len(X_train),
            "n_calib": len(X_calib) if X_calib is not None else 0,
            "n_test": len(X_test),
        }
        metric_payload.update(_finite_metrics("raw_test", raw_probability_metrics))
        metric_payload.update(
            _finite_metrics("calibrated_test", calibrated_probability_metrics)
        )
        if np.isfinite(recommended_accuracy):
            metric_payload.update({
                "recommended_threshold": recommended_threshold,
                "recommended_coverage": recommended_coverage,
                "recommended_accepted_accuracy": recommended_accuracy,
            })
        mlflow.log_metrics(metric_payload)

        param_payload = {
            "tier": args.tier,
            "dataset_size": len(X_train),
            "sample_limit": SAMPLE_LIMIT or "per-tier default",
            "test_source": TEST_SOURCE or "internal 80/20 split",
            "calibration_source": calibration_source_name,
            "calibration_method": calibration_method,
            "temperature": round(temperature_value, 6),
            "high_confidence_threshold": HIGH_CONFIDENCE_THRESHOLD,
            "target_accepted_accuracy": TARGET_ACCEPTED_ACCURACY,
            "calibration_bins": CALIBRATION_BINS,
            "train_cpu_threads": TRAIN_CPU_THREADS,
        }
        param_payload.update(training_params)
        mlflow.log_params(param_payload)

    client = MlflowClient()
    versions = client.get_latest_versions(model_name, stages=["None"])
    if versions: client.transition_model_version_stage(name=model_name, version=versions[0].version, stage="Staging")
    if KEEP_ALIVE:
        print("🏁 Completed. KEEP_ALIVE=1 -> pod sleeps for 1 hour...", flush=True)
        time.sleep(3600)
    else:
        print("🏁 Completed. Exiting.", flush=True)

if __name__ == "__main__":
    train_and_deploy()
