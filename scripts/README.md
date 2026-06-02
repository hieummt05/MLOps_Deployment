# English Emotion Scripts

This folder now keeps only scripts for the active English emotion NLP MLOps direction.
Legacy MoMo, Spotify, Google Play, Vietnamese review, and old report helper scripts live under `archive/legacy/scripts/`.

## Dataset Quality

Audit the current active training dataset:

```bash
./.mlops-venv/bin/python scripts/audit_english_emotion_dataset.py \
  --dataset model/dataset/english_emotion_train.csv
```

Optimize the active dataset toward the 150k data-centric target:

```bash
./.mlops-venv/bin/python scripts/optimize_english_emotion_dataset.py
```

The optimizer now builds the V3 150k dataset from the V1 100k base plus real
candidates, applies class caps, and rewrites a stratified 80/10/10 split. Main
defaults:

- base dataset: `data/processed/english_emotion_100k.csv`
- versioned output: `model/dataset/english_emotion_v3_150k.csv`
- active output: `model/dataset/english_emotion_train.csv`
- max per class: `25000`
- minimum targets: `anger=10000`, `disgust=8000`, `optimism=8000`, core classes `>=10000`

Put new real English comment candidate CSV files in:

```text
data/raw/english_emotion_candidates/
```

The optimizer accepts common text columns such as `text`, `cleaned_text`, `comment`, `review`, `content`, `body`, or `message`. If `label_name` and `confidence` are present, it uses them. Otherwise it can use teacher prediction CSVs from `docs/reports/english_emotion_predictions/` or weak keyword labeling.

Fetch public real candidate data:

```bash
./.mlops-venv/bin/python scripts/fetch_real_english_emotion_candidates.py \
  --include-sentiment140
```

Teacher-label unlabeled/sentiment-only candidates:

```bash
./.mlops-venv/bin/python scripts/label_english_emotion_candidates.py \
  --input data/raw/english_emotion_candidates/sentiment140_teacher_candidates.csv \
  --output data/raw/english_emotion_candidates/sentiment140_teacher_labeled.csv
```

The teacher-labeling script uses `--device auto` by default, so Hugging Face
fallback inference uses GPU `0` when CUDA is visible. Use `--device -1` only
when you intentionally want CPU inference.

## Dataset Build, Train, Release

Build hybrid gold/silver data:

```bash
./.mlops-venv/bin/python scripts/build_english_emotion_dataset.py
```

Run the baseline sanity check:

```bash
./.mlops-venv/bin/python scripts/train_english_emotion_baseline.py
```

Run RoBERTa training:

```bash
MLFLOW_TRACKING_URI=file:/tmp/english-emotion-mlruns \
CUDA_VISIBLE_DEVICES=0 REQUIRE_CUDA=true \
MODEL_FAMILY=roberta EPOCHS=1 BATCH_SIZE=4 EVAL_BATCH_SIZE=8 \
GRADIENT_ACCUMULATION_STEPS=4 FP16=true TF32=true \
./.mlops-venv/bin/python model/train.py \
  --dataset model/dataset/english_emotion_train.csv \
  --metrics-out docs/reports/english_emotion_roberta_metrics.json
```

Smoke train V3 before the full run:

```bash
CUDA_VISIBLE_DEVICES=0 REQUIRE_CUDA=true \
MLFLOW_TRACKING_URI=file:/tmp/english-emotion-mlruns \
MODEL_FAMILY=roberta MAX_SAMPLES=10000 EPOCHS=1 BATCH_SIZE=4 EVAL_BATCH_SIZE=8 \
GRADIENT_ACCUMULATION_STEPS=4 FP16=true TF32=true \
./.mlops-venv/bin/python model/train.py \
  --dataset model/dataset/english_emotion_train.csv \
  --metrics-out docs/reports/english_emotion_roberta_v3_150k_smoke_metrics.json
```

Validate V2 150k inputs and print the exact train/finalize commands:

```bash
./.mlops-venv/bin/python scripts/train_finalize_english_emotion_v2.py
```

The V2 wrapper requires GPU by default and sets `CUDA_VISIBLE_DEVICES=0`. Use
`--allow-cpu` only for tiny smoke tests.

Finalize the run:

```bash
MLFLOW_TRACKING_URI=file:/tmp/english-emotion-mlruns \
./.mlops-venv/bin/python scripts/finalize_english_emotion_run.py \
  --metrics docs/reports/english_emotion_roberta_metrics.json \
  --dataset-manifest data/processed/english_emotion_150k.manifest.json \
  --dataset-path model/dataset/english_emotion_train.csv
```

Compare the previous RoBERTa metrics with the V2 150k metrics:

```bash
./.mlops-venv/bin/python scripts/compare_english_emotion_releases.py \
  --old-metrics docs/reports/english_emotion_roberta_metrics.json \
  --new-metrics docs/reports/english_emotion_roberta_v2_150k_metrics.json
```
