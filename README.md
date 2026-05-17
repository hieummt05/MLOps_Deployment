# English Emotion NLP MLOps

Active direction: build an end-to-end MLOps system for English comment emotion analysis with RoBERTa, MLflow, FastAPI, static HTML/CSS/JavaScript, GitHub Actions, Kubernetes, and ArgoCD.

The actual web app stack now lives under `web-predict-emotion/`. Root-level
`backend`, `frontend`, `evidently-service`, `mlflow-server`, `argocd`, and
`k8s` duplicates were cleaned up; new work should use `web-predict-emotion/`
directly.

Legacy Vietnamese/Spotify/MoMo artifacts are kept for history and documented in `archive/legacy/README.md`.

## Main Workflow

1. Build a hybrid English emotion dataset (150k target, 200k stretch).
2. Fine-tune `roberta-base` as the production candidate model.
3. Log metrics and artifacts to MLflow/MinIO.
4. Promote only models that pass the deployment gate.
5. Serve the current Production model through `model-service`.
6. Use the frontend for single-comment analysis, dataset upload, training trigger, and report viewing.
7. Use GitHub Actions + ArgoCD for CI/CD and GitOps deployment.

## Key Files

- `docs/ENGLISH_EMOTION_MLOPS_IMPLEMENTATION_PLAN.md`: implementation plan.
- `docs/english_emotion_research_plan_atc.md`: paper/research direction.
- `scripts/build_english_emotion_dataset.py`: hybrid gold/silver dataset builder with review queue output.
- `scripts/audit_english_emotion_dataset.py`: lightweight dataset quality audit.
- `scripts/fetch_real_english_emotion_candidates.py`: fetch public real English candidate data.
- `scripts/label_english_emotion_candidates.py`: teacher-label unlabeled candidate comments.
- `scripts/optimize_english_emotion_dataset.py`: data-centric optimizer for the 150k English emotion dataset.
- `scripts/compare_english_emotion_releases.py`: compare V1/V2 metrics and dataset distributions.
- `model/train.py`: RoBERTa trainer with MLflow logging and sklearn sanity-check mode.
- `model/server.py`: model-serving API for MLflow pyfunc or local fallback.
- `web-predict-emotion/backend/main.py`: API gateway for prediction, upload, training trigger, runs, and reports.
- `web-predict-emotion/frontend/index.html`, `web-predict-emotion/frontend/styles.css`, `web-predict-emotion/frontend/app.js`: static customer/admin frontend.
- `.github/workflows/train-and-promote.yaml`: trainer image build, Airflow trigger, gated promotion.
- `argocd/application.yaml`: ArgoCD Application watching branch `deploy`, path `web-predict-emotion/k8s`.
- `scripts/archive_english_emotion_release.py`: archive one trained run into `deployment/releases/`.

## Dataset

Build the active dataset:

```bash
./.mlops-venv/bin/python scripts/build_english_emotion_dataset.py
```

Primary outputs:

- `data/processed/english_emotion_150k.csv`
- `data/processed/english_emotion_150k.manifest.json`
- `annotations/english_emotion_review_queue.csv`
- `model/dataset/english_emotion_train.csv`
- `reports/english_emotion_dataset_report.md`

The full duplicate annotation export is skipped by default. Use `--annotation
annotations/english_emotion_dataset.csv` only when you need a temporary manual
annotation file.

Audit the current active dataset:

```bash
./.mlops-venv/bin/python scripts/audit_english_emotion_dataset.py \
  --dataset model/dataset/english_emotion_train.csv
```

Optimize the active dataset with quality filtering, review queue routing, and
candidate replacement:

```bash
./.mlops-venv/bin/python scripts/optimize_english_emotion_dataset.py
```

Put real English candidate comment CSVs in `data/raw/english_emotion_candidates/`.
The optimizer writes:

- `model/dataset/english_emotion_v2_150k.csv`
- `model/dataset/english_emotion_v3_150k.csv`
- `model/dataset/english_emotion_train.csv`
- `data/processed/english_emotion_150k.csv`
- `data/processed/english_emotion_150k.manifest.json`
- `annotations/english_emotion_review_queue.csv`
- `reports/english_emotion_dataset_quality_report.md`

The current optimizer defaults build a V3 dataset from the V1 100k base,
cap each class at `25000`, target `disgust >= 8000`,
`optimism >= 8000`, `anger >= 10000`, and rewrite a stratified `80/10/10`
train/validation/test split.

Fetch public real candidates and optional Sentiment140 teacher candidates:

```bash
./.mlops-venv/bin/python scripts/fetch_real_english_emotion_candidates.py \
  --include-sentiment140
```

Teacher-label the unlabeled/sentiment-only candidate file before optimization:

```bash
./.mlops-venv/bin/python scripts/label_english_emotion_candidates.py \
  --input data/raw/english_emotion_candidates/sentiment140_teacher_candidates.csv \
  --output data/raw/english_emotion_candidates/sentiment140_teacher_labeled.csv
```

To add silver rows from an external CSV:

```bash
./.mlops-venv/bin/python scripts/build_english_emotion_dataset.py \
  --silver-csv data/raw/external_english_comments.csv \
  --silver-source-name external_english_comments
```

To opt into Sentiment140 weak-label silver rows:

```bash
./.mlops-venv/bin/python scripts/build_english_emotion_dataset.py --include-sentiment140-silver
```

Finalize a finished run against current and archive it for comparison:

```bash
./.mlops-venv/bin/python scripts/finalize_english_emotion_run.py \
  --metrics reports/english_emotion_roberta_metrics.json \
  --dataset-manifest data/processed/english_emotion_150k.manifest.json \
  --dataset-path model/dataset/english_emotion_train.csv
```

## Training

Smoke train a small RoBERTa run:

```bash
CUDA_VISIBLE_DEVICES=0 REQUIRE_CUDA=true \
MODEL_FAMILY=roberta MAX_SAMPLES=1000 EPOCHS=1 FP16=true TF32=true \
./.mlops-venv/bin/python model/train.py \
  --dataset model/dataset/english_emotion_train.csv \
  --metrics-out reports/english_emotion_roberta_smoke_metrics.json
```

Full training is intended to run through the trainer Docker image and Airflow DAG:

- DAG id: `english_emotion_train`
- model registry name: `english-emotion-roberta`
- experiment: `english-emotion-mlops`

Baseline sanity check:

```bash
./.mlops-venv/bin/python scripts/train_english_emotion_baseline.py
```

For V2 150k, validate inputs and print the exact train/finalize commands:

```bash
./.mlops-venv/bin/python scripts/train_finalize_english_emotion_v2.py
```

The V2 wrapper is GPU-first: it sets `CUDA_VISIBLE_DEVICES=0` and
`REQUIRE_CUDA=true` by default, so RoBERTa training fails fast if CUDA is not
visible instead of silently falling back to CPU.

Before full training, run a V3 smoke train:

```bash
CUDA_VISIBLE_DEVICES=0 REQUIRE_CUDA=true \
MLFLOW_TRACKING_URI=file:/tmp/english-emotion-mlruns \
MODEL_FAMILY=roberta MAX_SAMPLES=10000 EPOCHS=1 BATCH_SIZE=4 EVAL_BATCH_SIZE=8 \
GRADIENT_ACCUMULATION_STEPS=4 FP16=true TF32=true \
./.mlops-venv/bin/python model/train.py \
  --dataset model/dataset/english_emotion_train.csv \
  --metrics-out reports/english_emotion_roberta_v3_150k_smoke_metrics.json
```

Compare V1 and V2 after training:

```bash
./.mlops-venv/bin/python scripts/compare_english_emotion_releases.py \
  --old-metrics reports/english_emotion_roberta_metrics.json \
  --new-metrics reports/english_emotion_roberta_v2_150k_metrics.json
```

## Deployment Convention

- `deployment/current/`: metadata for the current production release.
- `deployment/releases/<release_id>/`: archived release snapshots.
- model binaries stay in MLflow/MinIO, not Git.
- `deployment/releases/<release_id>/artifacts/`: local comparison snapshot for model and dataset.
- release status values: `promoted`, `archived_not_better`, `archived_gate_failed`.

Promote a completed training run when metrics are available:

```bash
./.mlops-venv/bin/python scripts/promote_english_emotion_release.py \
  --metrics reports/english_emotion_roberta_metrics.json \
  --dataset-manifest data/processed/english_emotion_150k.manifest.json \
  --model-uri models:/english-emotion-roberta/Production
```

## Frontend

The static HTML/CSS/JavaScript frontend exposes:

- Customer: `Dashboard`, `Predict Comment`, `Upload Dataset`, `Dataset History`, `Training Runs`, `Review Queue`, `Reports`
- Admin: `Admin Dashboard`, `Dataset Management`, `Training Jobs`, `Model Registry`, `Candidate Comparison`, `Review Queue`, `Audit Log`, `System Reports`

Default demo users:

- `customer01` / `demo123`
- `admin` / `admin123`

The frontend calls the backend at `BACKEND_URL`, defaulting to `http://backend:8000`.

Runtime state is local JSON/JSONL under `data/runtime/` and is intentionally ignored by Git.

## CI/CD and GitOps

Service-image CI remains in `.github/workflows/ci.yaml`.

Training and promotion workflow:

```text
.github/workflows/train-and-promote.yaml
```

ArgoCD application:

```text
argocd/application.yaml
```

Apply once in the ArgoCD namespace:

```bash
kubectl apply -n argocd -f argocd/application.yaml
```
