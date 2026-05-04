# Hướng dẫn chạy lại đồ án MLOps từ A–Z

## Mục lục

- [1. Tổng quan đồ án](#1-tổng-quan-đồ-án)
- [2. Chuẩn bị môi trường (làm 1 lần)](#2-chuẩn-bị-môi-trường-làm-1-lần)
- [3. Tuần 1 — Thiết kế bài toán](#3-tuần-1--thiết-kế-bài-toán)
- [4. Tuần 2 — Pilot crawl + auto-label](#4-tuần-2--pilot-crawl--auto-label)
- [5. Tuần 3 — Mở rộng corpus + train baselines + MLflow](#5-tuần-3--mở-rộng-corpus--train-baselines--mlflow)
- [6. Tuần 4 — Đóng gói deployment artifacts](#6-tuần-4--đóng-gói-deployment-artifacts)
- [7. Tuần 5 — DVC + DagsHub + Label Studio](#7-tuần-5--dvc--dagshub--label-studio)
- [8. Tuần 6 — Airflow + CI/CD + Evidently](#8-tuần-6--airflow--cicd--evidently)
- [9. Tuần 7 — GitOps + Ingress + HPA + auto-train](#9-tuần-7--gitops--ingress--hpa--auto-train)
- [10. Tuần 8 — MLflow self-hosted (MySQL + MinIO)](#10-tuần-8--mlflow-self-hosted-mysql--minio)
- [Phụ lục A — Cheat sheet](#phụ-lục-a--cheat-sheet)
- [Phụ lục B — Khắc phục sự cố](#phụ-lục-b--khắc-phục-sự-cố)
- [Phụ lục C — Cài Harbor registry](#phụ-lục-c--cài-harbor-registry)

---

## 1. Tổng quan đồ án

**Bài toán nghiệp vụ:** phân loại review tiếng Việt trên Google Play (MoMo, Spotify) thành 2 nhãn: `positive`/`negative`, đồng thời nhận diện `user_need` từ nội dung review.

**Mục tiêu kỹ thuật:** dựng một nền tảng **MLOps** đầy đủ vòng đời, từ thu thập dữ liệu đến giám sát mô hình trong production, áp dụng **GitOps** trên **Kubernetes**.

**Kiến trúc cuối Tuần 8:**

```
GitHub  ──push──►  CI Workflow  ──build & push──►  Harbor Registry
                       │                                  │
                       ├── bump SHA  ──►  branch deploy  ─┘
                       │                       │
                       │                       ▼
                       │                  ArgoCD  ──auto sync──►  K8s cluster
                       │                                            │
                       │                                            ├── ns mlops-sentiment
                       │                                            │     ├─ frontend (Streamlit)
                       │                                            │     ├─ backend (FastAPI)
                       │                                            │     ├─ model-service ◄────┐
                       │                                            │     └─ crawler (CronJob)  │ pull model
                       │                                            │                            │
                       │                                            └── ns mlflow                │
                       │                                                  ├─ MLflow Server  ─────┘
                       │                                                  ├─ MySQL (metrics)
                       │                                                  └─ MinIO (artifacts)
                       │
                       └── trigger DAG  ──►  Airflow  ──spawn pod──►  Trainer  ──log──►  MLflow
```

**Workflow thường ngày sau khi setup xong:**
1. `git push` thay đổi service → CI build → ArgoCD sync → app cập nhật.
2. `git push` thay đổi `model/train.py` hoặc dataset → CI trigger DAG Airflow → train pod chạy → model mới đẩy lên MLflow → `model-service` tự pull.

---

## 2. Chuẩn bị môi trường (làm 1 lần)

### 2.1. Tools trên máy host

```bash
# Python venv riêng cho dự án
python3 -m venv .mlops-venv
.mlops-venv/bin/pip install --upgrade pip
.mlops-venv/bin/pip install \
    pandas scikit-learn==1.8.0 mlflow==2.17.2 evidently \
    google-play-scraper python-dotenv joblib matplotlib \
    fastapi uvicorn streamlit httpx requests pyyaml dvc[s3]

# Tools hệ thống
sudo apt-get update && sudo apt-get install -y curl jq git
```

Cài thêm theo hướng dẫn chính thức:
- **Docker** — https://docs.docker.com/engine/install/
- **k3d** — https://k3d.io/v5.6.0/#installation
- **kubectl** — https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/
- **helm** — https://helm.sh/docs/intro/install/

### 2.2. Tài khoản cần đăng ký

| Dịch vụ | Dùng cho tuần |
|---|---|
| **DagsHub** (free) | 5 (DVC remote + MLflow Tracking ban đầu) |
| **GitHub** (repo riêng) | 5–7 (GitOps) |
| **Harbor** local hoặc **Docker Hub** | 6–7 (registry image) |

### 2.3. Cấu trúc thư mục dự án

```
.
├── data/             # raw + processed CSV
├── annotations/      # file dán nhãn thủ công
├── reports/          # báo cáo, figures
├── models/           # baseline joblib (Tuần 3)
├── deployment/       # release artifact (Tuần 4)
├── scripts/          # script Python "research" (Tuần 1–4)
├── frontend/         # Streamlit (Tuần 7)
├── backend/          # FastAPI (Tuần 7)
├── model/            # serve + train code (Tuần 7–8)
├── crawler/          # google-play-scraper (Tuần 7)
├── mlflow-server/    # MLflow custom image (Tuần 8)
├── airflow/dags/     # DAG huấn luyện (Tuần 7)
├── k8s/              # Manifest k8s + ArgoCD App
│   ├── mlflow/       # Stack MLflow self-hosted (Tuần 8)
│   └── local/        # Bootstrap script cho cụm sandbox
├── .github/workflows/ # CI/CD (Tuần 7)
└── ProcessReport/    # báo cáo tiến độ tuần
```

### 2.4. Quy ước trong tài liệu

- Mọi lệnh chạy từ thư mục gốc dự án `/home/administrator/HK2_2025-2026/Đồ án chuyên ngành` trừ khi nói rõ.
- Ký hiệu `<...>` = giá trị bạn cần điền (vd `<dagshub_token>`).
- Khối "✅ Verify" = cách kiểm tra bước đó đã chạy đúng.

---

## 3. Tuần 1 — Thiết kế bài toán

> **Mục tiêu:** thống nhất domain, định nghĩa 2 bài toán phụ (`sentiment`, `user_need`), viết quy tắc gán nhãn.

**Đầu ra:** các file tài liệu thiết kế trong `docs/`.

**Việc cần làm:** đọc + cập nhật các file dưới đây cho khớp với quyết định nhóm.

```bash
docs/QUY_TAC_LAM_VIEC_DO_AN.md     # quy tắc làm việc nhóm
docs/annotation_guideline.md       # quy tắc gán nhãn
docs/labels.md                     # định nghĩa nhãn
docs/momo_dataset_plan.md          # kế hoạch dùng MoMo làm pilot
docs/momo_label_examples.md        # ví dụ minh hoạ
docs/pilot_checklist.md            # checklist hoàn thành pilot
```

Tuần này không có lệnh chạy code.

---

## 4. Tuần 2 — Pilot crawl + auto-label

> **Mục tiêu:** crawl ~200 review MoMo từ Google Play, auto-label rồi review tay để có bộ pilot 194 dòng "gold".

**Đầu ra:**
- `data/raw/momo_google_play_reviews.csv` (raw)
- `annotations/momo_pilot_dataset.csv` (template label)
- `data/processed/momo_dataset_gold.csv` (sạch, 194 dòng)
- `reports/momo_finalization_report.md`

**Lệnh:**

```bash
# 4.1 Crawl
.mlops-venv/bin/python scripts/fetch_momo_reviews.py

# 4.2 Auto-label sentiment + user_need
.mlops-venv/bin/python scripts/auto_label_momo_dataset.py

# 4.3 Tách hàng đợi review tay (~99 dòng đáng nghi)
.mlops-venv/bin/python scripts/build_review_queue.py

# 4.4 Review tay (CLI tương tác)
.mlops-venv/bin/python scripts/review_momo_queue.py

# 4.5 Finalize
.mlops-venv/bin/python scripts/finalize_momo_dataset.py
```

**✅ Verify:** mở `data/processed/momo_dataset_gold.csv`, đếm 194 dòng, xem cột `sentiment` có cả `positive` và `negative`.

---

## 5. Tuần 3 — Mở rộng corpus + train baselines + MLflow

> **Mục tiêu:** crawl 16k review từ nhiều app, dán nhãn nâng cao, train 3 baseline (LR/SVM/MLP), log lên MLflow + Evidently.

**Đầu ra:**
- `data/processed/google_play_reviews_gold_v5_sentiment500.csv` (gold cuối cùng)
- `models/baselines{,_svm,_mlp}/{sentiment,user_need}/model.joblib`
- `reports/figures/` (confusion matrix, biểu đồ)
- MLflow run trong `mlruns/`
- Evidently dashboard

**Lệnh:**

```bash
# 5.1 Crawl + auto-label
.mlops-venv/bin/python scripts/fetch_google_play_corpus.py
.mlops-venv/bin/python scripts/build_priority_review_sample.py
.mlops-venv/bin/python scripts/build_sentiment_review_sample.py

# 5.2 Review tay (chạy nhiều phiên)
.mlops-venv/bin/python scripts/review_all_batches.py
.mlops-venv/bin/python scripts/combine_reviewed_batches.py
.mlops-venv/bin/python scripts/merge_reviewed_batches_into_queue.py

# 5.3 Train 3 baseline
.mlops-venv/bin/python scripts/train_baseline_lr.py
.mlops-venv/bin/python scripts/train_baseline_svm.py
.mlops-venv/bin/python scripts/train_baseline_mlp.py

# 5.4 Benchmark + figures
.mlops-venv/bin/python scripts/run_model_benchmarks.py
.mlops-venv/bin/python scripts/compare_baselines.py
.mlops-venv/bin/python scripts/generate_baseline_figures.py
.mlops-venv/bin/python scripts/run_resource_profile.py

# 5.5 MLflow UI + push experiments
bash scripts/start_mlflow_ui.sh                  # http://localhost:5000
.mlops-venv/bin/python scripts/log_experiments_to_mlflow.py
.mlops-venv/bin/python scripts/log_week3_demo_to_mlflow.py

# 5.6 Evidently UI + push prediction
bash scripts/start_evidently_ui.sh               # http://localhost:8000
.mlops-venv/bin/python scripts/push_predictions_to_evidently.py
.mlops-venv/bin/python scripts/push_week3_demo_to_evidently.py
```

**✅ Verify:**
- MLflow UI hiển thị ≥ 6 run (3 model × 2 task)
- Evidently UI có project với data drift report

---

## 6. Tuần 4 — Đóng gói deployment artifacts

> **Mục tiêu:** chọn baseline tốt nhất, đóng thành "release" có metadata đầy đủ.

**Đầu ra:**
- `deployment/current/{models,datasets,reports}/` — bản đang dùng
- `deployment/releases/<release_id>/` — bản phát hành kèm timestamp
- `deployment/releases/INDEX.md`

**Lệnh:**

```bash
# 6.1 Đóng release từ baseline tốt nhất
.mlops-venv/bin/python scripts/sync_deployment_artifacts.py
.mlops-venv/bin/python scripts/build_release_index.py

# 6.2 Push metadata vào MLflow + Evidently
.mlops-venv/bin/python scripts/log_current_deployment_to_mlflow.py
.mlops-venv/bin/python scripts/push_current_deployment_to_evidently.py
```

**✅ Verify:** `deployment/releases/INDEX.md` liệt kê đúng release ID và đường dẫn.

---

## 7. Tuần 5 — DVC + DagsHub + Label Studio

> **Mục tiêu:** tách bạch quản lý code (Git) và quản lý dữ liệu lớn (DVC), đẩy data lên DagsHub. Tích hợp Label Studio để dán nhãn tiếp.

**Đầu ra:**
- `.dvc/`, `.dvcignore`, `dvc.yaml`
- File `.dvc` track dataset trong Git
- Data nằm trên DagsHub remote (S3-compatible)
- Container Label Studio chạy local

**Lệnh:**

```bash
# 7.1 Init Git + DVC + remote DagsHub
git init
dvc init
dvc remote add -d origin s3://dagshub.com/Hiunehihi/MLOps_Deployment.git
dvc remote modify origin endpointurl https://dagshub.com/Hiunehihi/MLOps_Deployment.s3
dvc remote modify origin --local access_key_id     <dagshub_user_token>
dvc remote modify origin --local secret_access_key <dagshub_user_token>

# 7.2 Track dataset
dvc add data/processed/google_play_reviews_gold_v5_sentiment500.csv
git add data/processed/*.dvc .gitignore .dvc/config
git commit -m "track gold dataset"
dvc push
git push origin main

# 7.3 Label Studio (tuỳ chọn)
docker run -it -p 8081:8080 \
    -v "$(pwd)/label-studio-data:/label-studio/data" \
    heartexlabs/label-studio:latest
# Truy cập http://localhost:8081
# Tạo project Text Classification 2 nhãn
# Import data/raw/google_play_reviews_corpus_16k.csv
```

> ⚠️ **Lưu ý bảo mật:** không commit token DagsHub thật vào file public. Giữ ở `.dvc/config.local` (đã trong `.gitignore`).

**✅ Verify:**
- `dvc status` không hiển thị "missing"
- Vào DagsHub repo thấy file CSV trong tab "Data"

---

## 8. Tuần 6 — Airflow + CI/CD + Evidently

> **Mục tiêu:** dựng cụm K8s đầu tiên, cài Airflow, đóng gói `model-service` + `evidently-ui` thành image, đẩy lên Harbor, deploy lên cụm.

**Đầu ra:**
- Airflow chạy trên namespace `airflow`
- Harbor registry có image `mlops/model-service`, `mlops/evidently-ui`
- `evidently-service` + `evidently-ui` chạy trên cụm

**Lệnh:**

```bash
# 8.1 Cài Airflow (Helm)
helm repo add apache-airflow https://airflow.apache.org
helm install airflow apache-airflow/airflow \
    --namespace airflow --create-namespace

# 8.2 Mount dataset huấn luyện vào pod scheduler
SCHED=$(kubectl -n airflow get pod -l component=scheduler \
        -o jsonpath='{.items[0].metadata.name}')

# Tạo thư mục đích TRƯỚC (kubectl cp dùng tar — không tự tạo dir cha)
kubectl -n airflow exec $SCHED -c scheduler -- \
    mkdir -p /opt/airflow/dags/dataset

# Copy file vào pod (cần flag -c scheduler vì pod có nhiều container)
kubectl -n airflow cp \
    data/processed/google_play_reviews_gold_v5_sentiment500.csv \
    $SCHED:/opt/airflow/dags/dataset/spotify_reviews_raw.csv -c scheduler

# Verify
kubectl -n airflow exec $SCHED -c scheduler -- \
    ls -lh /opt/airflow/dags/dataset/

# ⚠ File này nằm trong filesystem tạm của pod — khi scheduler restart sẽ mất.
#   Production nên mount PVC vào /opt/airflow/dags/dataset thay vì kubectl cp.

# 8.3 Cài Harbor cục bộ — xem Phụ lục C bên dưới

# 8.4 Build & push image (script tự động hoá)
HARBOR_HOST=192.168.125.135:8083 HARBOR_PROJECT=mlops \
    bash scripts/deploy_week6_redeploy.sh
```

**✅ Verify:**
- `kubectl -n airflow get pods` thấy `airflow-scheduler`, `airflow-webserver` Running
- Vào Harbor UI thấy image `mlops/model-service:week6-redeploy`

---

## 9. Tuần 7 — GitOps + Ingress + HPA + auto-train

> **Mục tiêu:** đóng kín vòng tự động hoá. `git push` → image tự build → ArgoCD tự sync. HPA tự scale theo tải. Code train đổi → DAG Airflow tự kích hoạt.

**Đầu ra mới (so với Tuần 6):**
- 4 service code: `frontend/`, `backend/`, `model/`, `crawler/`
- 8 manifest k8s trong `k8s/`
- 2 GitHub Actions: `ci.yaml`, `train-trigger.yaml`
- DAG Airflow `airflow/dags/spotify_train_dag.py`
- Bootstrap script `k8s/local/bootstrap.sh`

Có 3 cách chạy: `9.A` (compose local — nhanh nhất), `9.B` (k3d sandbox — verify đầy đủ), `9.C` (production GitOps).

### 9.A. Local — chỉ cần Docker

```bash
# 1. Build 5 image
docker build -t spotify/frontend:dev      -f frontend/Dockerfile      frontend
docker build -t spotify/backend:dev       -f backend/Dockerfile       backend
docker build -t spotify/model-service:dev -f model/Dockerfile.serve   model
docker build -t spotify/crawler:dev       -f crawler/Dockerfile       crawler
docker build -t spotify/model-trainer:dev -f model/Dockerfile.train   model

# 2. Chạy stack với baseline joblib từ Tuần 3 (không cần DagsHub)
LOCAL_MODEL_PATH=/models/baselines/sentiment/model.joblib docker compose up
```

Truy cập:
- Frontend: http://localhost:8501
- Backend health: http://localhost:8000/health
- Model health: http://localhost:8001/health

```bash
# Test predict
curl -X POST http://localhost:8000/predict \
     -H 'Content-Type: application/json' \
     -d '{"text":"app rất tệ, hay crash"}'

# Dừng
docker compose down
```

**✅ Verify:** `curl /predict` trả JSON có `label` và `score`.

### 9.B. k3d sandbox — verify Ingress + HPA + ArgoCD

```bash
# 1. Tạo cụm k3d (vô hiệu Traefik mặc định để dùng Nginx Ingress)
k3d cluster create mlops-week7 --servers 1 --agents 1 \
    --port "8088:80@loadbalancer" --port "8443:443@loadbalancer" \
    --api-port 6550 --k3s-arg '--disable=traefik@server:0'

# 2. Sửa kubeconfig (k3d set host.docker.internal — không thông trên WSL)
kubectl config set-cluster k3d-mlops-week7 --server=https://127.0.0.1:6550

# 3. Cài 3 thành phần platform
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/cloud/deploy.yaml
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v2.13.1/manifests/install.yaml
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json \
    -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'

# 4. Pre-pull image controller (network chậm hay treo)
docker pull registry.k8s.io/ingress-nginx/controller:v1.11.3

# 5. Import 4 image app vào cụm
k3d image import spotify/{frontend,backend,model-service,crawler}:dev -c mlops-week7

# 6. Bootstrap stack (script tự đổi image Harbor → spotify/*:dev, bỏ pull secrets)
bash k8s/local/bootstrap.sh

# 7. Test routing qua Ingress
curl -H "Host: spotify-mlops.local" http://localhost:8088/api/health
curl -H "Host: spotify-mlops.local" http://localhost:8088/model/health
curl -H "Host: spotify-mlops.local" http://localhost:8088/

# 8. Test HPA scale-up
kubectl -n mlops-sentiment run loadgen --image=busybox --restart=Never -it --rm -- \
    /bin/sh -c "for i in \$(seq 1 8); do (while true; do wget -qO- http://backend:8000/health > /dev/null; done) & done; sleep 90"
kubectl -n mlops-sentiment get hpa -w   # backend scale 1 → 3 khi cpu vượt 70%

# 9. Khi xong dọn dẹp
k3d cluster delete mlops-week7
```

**✅ Verify:**
- 3 lệnh `curl` đều trả 200
- `kubectl get hpa` thấy `backend  cpu: 265%/70%  3/3` lúc bắn tải

### 9.C. Production GitOps

```bash
# 1. Sửa các giá trị <REPLACE> trong:
#    - k8s/argocd-application.yaml      → repoURL của bạn
#    - model/server.py, model/train.py  → MLFLOW_TRACKING_URI (Tuần 8 đổi sang self-hosted)
#    - airflow/dags/spotify_train_dag.py → MLFLOW_TRACKING_URI

# 2. Cài giống §9.B nhưng trên cụm thật (k3s, EKS, GKE,…)

# 3. Tạo các Secret thật
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/airflow-rbac.yaml
kubectl -n mlops-sentiment create secret generic mlflow-credentials \
    --from-literal=MLFLOW_TRACKING_USERNAME=<dagshub_user> \
    --from-literal=MLFLOW_TRACKING_PASSWORD=<dagshub_token>
kubectl -n mlops-sentiment create secret docker-registry harbor-creds \
    --docker-server=192.168.125.135:8083 \
    --docker-username=<harbor_user> --docker-password=<harbor_pass>

# 4. ArgoCD Application — theo dõi branch deploy
kubectl apply -n argocd -f k8s/argocd-application.yaml

# 5. GitHub Repo → Settings → Secrets and variables → Actions:
#    HARBOR_USERNAME, HARBOR_PASSWORD

# 6. Push code
git add -A
git commit -m "week 7: GitOps stack"
git push origin main

# 7. Sửa hosts trên máy dev
echo "<INGRESS_NODE_IP> spotify-mlops.local" | sudo tee -a /etc/hosts
```

**Sau bước 7 mọi lần `git push` sẽ tự:**
- Build image cho service đã đổi → push Harbor → bump SHA trong `k8s/spotify-app.yaml` → push branch `deploy`
- ArgoCD phát hiện diff → sync lên cụm
- Nếu đổi `model/train.py` hoặc `model/dataset/`: workflow `train-trigger.yaml` build trainer image, inject DAG vào Airflow scheduler, gọi `airflow dags trigger spotify_train`

---

## 10. Tuần 8 — MLflow self-hosted (MySQL + MinIO)

> **Mục tiêu:** thay DagsHub bằng stack tự dựng để chủ động dữ liệu, làm bước đệm sang AWS S3 ở Tuần 9.

### 10.0. Kiến trúc

```
                  ┌───────────────────────────┐
   client (model- │   MLflow Tracking Server  │   namespace: mlflow
   service, train,│   Deployment, port 5000   │   image: spotify/mlflow-server:dev
   notebook)      └────┬─────────────────┬────┘
        ─── HTTP ─►    │                 │
                       │ runs/metrics    │ artifacts (S3 API)
                       ▼                 ▼
                ┌────────────┐    ┌────────────────────┐
                │  MySQL 8   │    │ MinIO              │
                │ StatefulSet│    │ Deployment         │
                │ PVC 5Gi    │    │ PVC 20Gi           │
                │ ns: mlflow │    │ bucket: mlflow-art │
                └────────────┘    └────────────────────┘
```

**Vai trò 2 store:**
- **MySQL** giữ siêu dữ liệu (params, metrics, tags, runs) — lượng nhỏ, cần ACID, query nhanh
- **MinIO** giữ artifact (model file, plot) — lượng lớn, blob, API S3

### 10.1. Đã thêm / sửa file gì

**Mới (8 file):**
```
mlflow-server/Dockerfile               # Python 3.11 + mlflow + pymysql + boto3
mlflow-server/requirements.txt
k8s/mlflow/namespace.yaml
k8s/mlflow/mysql.yaml                  # Secret + Service headless + StatefulSet PVC 5Gi
k8s/mlflow/minio.yaml                  # Secret + PVC 20Gi + Deploy + Job tạo bucket
k8s/mlflow/mlflow.yaml                 # Service + Deploy (initContainer wait-mysql)
k8s/mlflow/ingress.yaml                # 2 host: mlflow.* + minio.*
k8s/local/mlflow-bootstrap.sh          # Apply + clone Secret S3 sang ns app
```

**Sửa (5 file):**
| File | Thay đổi |
|---|---|
| `model/server.py`, `model/train.py` | Default `MLFLOW_TRACKING_URI` từ DagsHub → `http://mlflow.mlflow.svc:5000` |
| `airflow/dags/spotify_train_dag.py` | Đổi Secret `mlflow-credentials` → `mlflow-s3-credentials`, thêm 2 env `MLFLOW_S3_ENDPOINT_URL` + `AWS_DEFAULT_REGION` |
| `k8s/spotify-app.yaml` (block model-service) | `envFrom` đổi sang `mlflow-s3-credentials`, thêm 2 env như trên |
| `model/requirements-{serve,train}.txt` | Thêm `boto3==1.35.63` |

### 10.2. k3d sandbox

```bash
# 1. Build image MLflow tracking server
docker build -q -t spotify/mlflow-server:dev mlflow-server

# 2. Pre-pull image nặng
docker pull mysql:8.0
docker pull minio/minio:RELEASE.2024-10-13T13-34-11Z
docker pull minio/mc:RELEASE.2024-10-08T09-37-26Z

# 3. Import vào cụm Tuần 7 (cụm phải đang chạy)
k3d image import spotify/mlflow-server:dev mysql:8.0 -c mlops-week7

# 4. Bootstrap (script tự apply 4 manifest theo thứ tự + clone Secret)
bash k8s/local/mlflow-bootstrap.sh

# 5. Smoke test: log một run thật
kubectl --context k3d-mlops-week7 -n mlflow run mlflow-test --restart=Never \
    --image=spotify/mlflow-server:dev --image-pull-policy=IfNotPresent --command -- \
    python -c "
import os, mlflow
os.environ['MLFLOW_S3_ENDPOINT_URL']='http://minio.mlflow.svc:9000'
os.environ['AWS_ACCESS_KEY_ID']='mlflowS3User'
os.environ['AWS_SECRET_ACCESS_KEY']='minioStrongPwd!2026'
mlflow.set_tracking_uri('http://mlflow.mlflow.svc:5000')
mlflow.set_experiment('smoke-test')
with mlflow.start_run() as r:
    mlflow.log_metric('accuracy', 0.92)
    mlflow.log_param('algo', 'tfidf+lr')
    mlflow.log_text('hello', 'note.txt')
    print('run_id', r.info.run_id)
"
kubectl -n mlflow logs mlflow-test
kubectl -n mlflow delete pod mlflow-test
```

**✅ Verify:**

```bash
# Artifact phải xuất hiện trên MinIO:
kubectl -n mlflow exec deploy/minio -- sh -c \
   'mc alias set local http://localhost:9000 $MINIO_ROOT_USER $MINIO_ROOT_PASSWORD; \
    mc ls -r local/mlflow-artifacts/'
# → <run_id>/artifacts/note.txt

# Metrics + params phải vào MySQL:
kubectl -n mlflow exec mysql-0 -- sh -c \
   'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" mlflow -e \
    "SELECT \`key\`, value FROM metrics; SELECT \`key\`, value FROM params;"'
# → accuracy=0.92, algo=tfidf+lr
```

**Mở UI:**
```bash
kubectl -n mlflow port-forward svc/mlflow 5000:5000  # http://localhost:5000
kubectl -n mlflow port-forward svc/minio  9001:9001  # http://localhost:9001
# Login MinIO: mlflowS3User / minioStrongPwd!2026
```

### 10.3. Production

```bash
# 1. KHÔNG commit password vào manifest. Tạo Secret bằng tay TRƯỚC khi apply,
#    rồi xoá block stringData trong k8s/mlflow/{mysql,minio}.yaml.
kubectl create namespace mlflow
kubectl -n mlflow create secret generic mysql-credentials \
    --from-literal=MYSQL_ROOT_PASSWORD=<root_pwd> \
    --from-literal=MYSQL_DATABASE=mlflow \
    --from-literal=MYSQL_USER=mlflow \
    --from-literal=MYSQL_PASSWORD=<mlflow_pwd>
kubectl -n mlflow create secret generic minio-credentials \
    --from-literal=AWS_ACCESS_KEY_ID=<s3_key> \
    --from-literal=AWS_SECRET_ACCESS_KEY=<s3_secret>

# 2. Apply manifest theo thứ tự (đợi MySQL ready trước khi apply mlflow.yaml)
kubectl apply -f k8s/mlflow/namespace.yaml
kubectl apply -f k8s/mlflow/mysql.yaml
kubectl apply -f k8s/mlflow/minio.yaml
kubectl -n mlflow rollout status statefulset/mysql --timeout=180s
kubectl -n mlflow wait --for=condition=available deploy/minio --timeout=120s
kubectl apply -f k8s/mlflow/mlflow.yaml
kubectl apply -f k8s/mlflow/ingress.yaml

# 3. Clone Secret minio-credentials → mlops-sentiment/mlflow-s3-credentials
kubectl get secret minio-credentials -n mlflow -o yaml \
  | sed -e 's/namespace: mlflow/namespace: mlops-sentiment/' \
        -e 's/name: minio-credentials/name: mlflow-s3-credentials/' \
        -e '/uid:/d' -e '/resourceVersion:/d' -e '/creationTimestamp:/d' \
  | kubectl apply -f -

# 4. (Tuỳ chọn) GitOps — thêm "k8s/mlflow/*.yaml" vào trường directory.include
#    của k8s/argocd-application.yaml, push lên main, ArgoCD sẽ tự sync.

# 5. Migrate sang AWS S3 (Tuần 9):
#    - Xoá Deployment/Service/PVC minio
#    - Đổi DEFAULT_ARTIFACT_ROOT trong mlflow.yaml: "s3://<bucket>/"
#    - Xoá env MLFLOW_S3_ENDPOINT_URL ở mlflow.yaml + spotify-app.yaml + DAG
#    - Tạo lại Secret bằng AWS access key thật
#    - KHÔNG cần đổi code Python
```

**✅ Verify (production):**

| Check | Lệnh / cách kiểm |
|---|---|
| MySQL ready | `kubectl -n mlflow get pod mysql-0` → `1/1` |
| MinIO bucket có | `kubectl -n mlflow logs job/minio-mc-init` thấy "bucket ready" |
| MLflow lên | `curl http://mlflow.spotify-mlops.local/api/2.0/mlflow/experiments/search` trả JSON |
| Train pipeline ghi vào MLflow self-hosted | trigger DAG, vào MLflow UI thấy run mới với `artifact_uri = s3://...` |

---

## Phụ lục A — Cheat sheet

| Mục tiêu | File / lệnh |
|---|---|
| Crawl review | `scripts/fetch_*` (Tuần 2–3) hoặc `crawler/crawler.py` (Tuần 7) |
| Auto-label | `scripts/auto_label_momo_dataset.py` |
| Review tay | `scripts/review_*.py` |
| Finalize gold | `scripts/finalize_momo_dataset.py` |
| Train baseline | `scripts/train_baseline_{lr,svm,mlp}.py` (research) hoặc `model/train.py` (prod) |
| Benchmark + figures | `scripts/run_model_benchmarks.py`, `scripts/generate_baseline_figures.py` |
| Log MLflow | `scripts/log_*` |
| Evidently dashboard | `scripts/push_*` + `scripts/start_evidently_ui.sh` |
| Đóng release | `scripts/sync_deployment_artifacts.py`, `scripts/build_release_index.py` |
| DVC sync data | `dvc add` → `git add *.dvc` → `dvc push && git push` |
| Build image | `docker build -t spotify/<svc>:dev …` |
| Local stack (compose) | `docker compose up` |
| K8s sandbox app | `bash k8s/local/bootstrap.sh` |
| K8s sandbox MLflow | `bash k8s/local/mlflow-bootstrap.sh` |
| GitOps deploy | `git push origin main` (CI lo phần còn lại) |

---

## Phụ lục B — Khắc phục sự cố

### B.1. Tuần 1–6 (research / setup)

| Triệu chứng | Cách xử lý |
|---|---|
| `dvc push` báo `Forbidden` | Token DagsHub sai/hết hạn — tạo lại trong Settings → Tokens |
| `pip install dvc[s3]` lỗi `boto3` | Cài `pip install dvc==3.x dvc-s3` riêng |
| `mlflow ui` không thấy run | Đang dùng tracking URI khác — check `mlflow.set_tracking_uri()` |
| Helm install Airflow OOM | Giảm replicas worker xuống 1: `--set workers.replicas=1` |
| `kubectl cp` báo `tar: /opt/airflow/dags/dataset: Cannot open: No such file or directory` | Thư mục đích chưa tồn tại — chạy `kubectl exec $POD -- mkdir -p <path>` trước rồi cp |
| `kubectl cp` báo `Defaulted container "scheduler" out of: …` rồi treo | Pod nhiều container — thêm flag `-c scheduler` (hoặc tên container đúng) vào lệnh cp |

### B.2. Tuần 7 (k8s app)

| Triệu chứng | Cách xử lý |
|---|---|
| `kubectl` báo `dial tcp 0.0.0.0:xxxx connect refused` sau khi tạo k3d | Sửa kubeconfig: `kubectl config set-cluster k3d-<name> --server=https://127.0.0.1:<api-port>` |
| `frontend Readiness probe failed: 404` | Streamlit không có `/_stcore/health` — đã đổi probe sang `/` |
| `crawler CrashLoopBackOff` | Đã chuyển sang CronJob (không dùng Deployment cho one-shot) |
| `model-service: model_loaded=false` | Set `LOCAL_MODEL_PATH` cho dev hoặc cấu hình MLflow đầy đủ |
| `InconsistentVersionWarning` khi load joblib | Đồng bộ `scikit-learn==1.8.0` ở mọi container |
| Ingress controller `ContainerCreating` lâu | `docker pull registry.k8s.io/ingress-nginx/controller:v1.11.3` trước |
| HPA `cpu: <unknown>` | Patch `--kubelet-insecure-tls` cho metrics-server |
| `failed calling webhook validate.nginx.ingress.kubernetes.io` | Đợi `ingress-nginx-controller` ready trước khi apply Ingress |

### B.3. Tuần 8 (MLflow self-hosted)

| Triệu chứng | Cách xử lý |
|---|---|
| `mysql-0 ContainerCreating` lâu | `docker pull mysql:8.0 && k3d image import mysql:8.0 -c <cluster>` |
| MLflow CrashLoopBackOff log `Can't connect to MySQL server` | Đợi `kubectl -n mlflow rollout status statefulset/mysql` rồi mới apply mlflow.yaml |
| Log `Bucket mlflow-artifacts does not exist` | Đợi Job: `kubectl -n mlflow wait --for=condition=complete job/minio-mc-init --timeout=120s` |
| `model-service: NoCredentialsError` | Clone lại Secret sang `mlops-sentiment` (bước 10.3 step 3) |
| `Access Denied` khi đẩy artifact | MinIO credentials 2 namespace lệch — re-clone bằng `sed`, không tạo tay 2 lần |
| Run mới vẫn vào DagsHub | `kubectl -n mlops-sentiment rollout restart deploy/model-service` |
| Lỗi syntax tại `key` khi query MySQL | `key` là reserved word, escape: `` SELECT `key`, value FROM metrics `` |

---

## Phụ lục C — Cài Harbor registry

> Harbor là registry image private dùng từ Tuần 6. Process Report pin `192.168.125.135:8083` (HTTP) — gợi ý cài qua **offline installer** trên máy host. Có 2 cách dưới đây, chọn 1.

### C.1. Phương án A — Offline installer (khuyến nghị)

Cài Harbor như dịch vụ docker-compose trên máy host độc lập với cụm K8s.

**Yêu cầu:**
- Máy Linux có Docker + Docker Compose v2 (`docker compose version` không lỗi)
- ≥ 4 GB RAM, ≥ 10 GB disk free trên `/data`
- IP cố định trong LAN (vd `192.168.125.135`)
- Port 8083 (theo Process Report) chưa ai chiếm

**Các bước cài:**

```bash
# 1. Tải installer offline (~600MB) — đổi version mới nhất ở
#    https://github.com/goharbor/harbor/releases
cd /opt
sudo wget https://github.com/goharbor/harbor/releases/download/v2.11.1/harbor-offline-installer-v2.11.1.tgz
sudo tar xzf harbor-offline-installer-v2.11.1.tgz
cd harbor

# 2. Tạo file config từ template
sudo cp harbor.yml.tmpl harbor.yml

# 3. Sửa harbor.yml — đổi 4 chỗ:
sudo nano harbor.yml
```

Trong `harbor.yml`:
```yaml
hostname: 192.168.125.135       # IP/hostname Harbor
http:
  port: 8083                    # cổng HTTP (theo Process Report)
# https:                        # ⚠ COMMENT toàn bộ block https nếu chỉ HTTP
#   port: 443
#   certificate: ...
#   private_key: ...
harbor_admin_password: <strong_password>
data_volume: /data              # nơi lưu image, dùng disk to
```

```bash
# 4. Prepare config + cài
sudo ./prepare
sudo ./install.sh
# Khi xong sẽ in: "----Harbor has been installed and started successfully----"

# 5. Mở UI: http://192.168.125.135:8083  (admin / <strong_password>)

# 6. Tạo project "mlops" qua API (hoặc qua UI: New Project)
curl -u admin:<strong_password> -X POST \
     http://192.168.125.135:8083/api/v2.0/projects \
     -H "Content-Type: application/json" \
     -d '{"project_name":"mlops","public":false}'
```

**✅ Verify:**
```bash
cd /opt/harbor && sudo docker compose ps
# Tất cả container "Up (healthy)": harbor-core, harbor-db, harbor-jobservice,
# harbor-portal, nginx, redis, registry, registryctl
```

### C.2. Cấu hình client để push/pull (1 lần / mỗi máy)

Vì Harbor chạy HTTP, Docker và containerd phải biết đây là insecure registry.

**Trên máy có Docker (CI runner, máy dev):**
```bash
sudo tee /etc/docker/daemon.json > /dev/null <<'EOF'
{
  "insecure-registries": ["192.168.125.135:8083"]
}
EOF
sudo systemctl restart docker

docker login 192.168.125.135:8083    # admin / <strong_password>
docker tag spotify/frontend:dev 192.168.125.135:8083/mlops/frontend:test
docker push 192.168.125.135:8083/mlops/frontend:test
```

**Trên cụm k3d (để pull được image):**
```bash
cat > /tmp/registries.yaml <<'EOF'
mirrors:
  "192.168.125.135:8083":
    endpoint:
      - "http://192.168.125.135:8083"
EOF

# Tạo lại cụm k3d với --registry-config
k3d cluster delete mlops-week7
k3d cluster create mlops-week7 --servers 1 --agents 1 \
    --port "8088:80@loadbalancer" --api-port 6550 \
    --k3s-arg '--disable=traefik@server:0' \
    --registry-config /tmp/registries.yaml
```

### C.3. Robot account cho GitHub Actions

Harbor UI → project `mlops` → tab **Robot Accounts** → **New Robot Account**:
- Name: `github-actions`
- Permissions: tick `Pull` và `Push` cho Repository
- Bấm **Add** → copy giá trị **Token** (chỉ hiện 1 lần)

Set vào GitHub repo → Settings → Secrets and variables → Actions:
- `HARBOR_USERNAME` = `robot$mlops+github-actions`
- `HARBOR_PASSWORD` = `<token vừa copy>`

### C.4. Phương án B — Helm chart trong cụm K8s

Chỉ chọn khi muốn Harbor chạy như 1 thành phần của chính cụm GitOps.

```bash
helm repo add harbor https://helm.goharbor.io
helm install harbor harbor/harbor --namespace harbor --create-namespace \
    --set expose.type=ingress \
    --set expose.ingress.hosts.core=harbor.spotify-mlops.local \
    --set expose.tls.enabled=false \
    --set externalURL=http://harbor.spotify-mlops.local \
    --set harborAdminPassword=<pwd> \
    --set persistence.enabled=true
```

Thêm `harbor.spotify-mlops.local` vào `/etc/hosts` của máy dev:
```bash
echo "<INGRESS_NODE_IP> harbor.spotify-mlops.local" | sudo tee -a /etc/hosts
```

### C.5. Vận hành thường ngày

```bash
# Restart Harbor (giữ nguyên image)
cd /opt/harbor
sudo docker compose down
sudo docker compose up -d

# Backup image + DB
sudo tar czf /backup/harbor-data-$(date +%F).tgz /data
sudo docker exec harbor-db pg_dumpall -U postgres > /backup/harbor-db-$(date +%F).sql

# Garbage Collection (xoá image cũ không được tag)
# UI: Administration → Garbage Collection → Run
```

### C.6. Khắc phục sự cố Harbor

| Triệu chứng | Cách xử lý |
|---|---|
| `./install.sh` báo `docker compose not installed` | `sudo apt install docker-compose-plugin` |
| `docker push` báo `http: server gave HTTP response to HTTPS client` | Daemon chưa biết insecure — sửa `/etc/docker/daemon.json` rồi `systemctl restart docker` |
| Pod K8s `ImagePullBackOff` từ Harbor | Cụm k3d/k3s thiếu `registries.yaml` — tạo lại cụm với `--registry-config` |
| `connection refused` khi push từ máy khác | Firewall chặn 8083 — `sudo ufw allow 8083/tcp` |
| Quên password admin | `cd /opt/harbor && sudo docker compose down`, sửa `harbor_admin_password` trong `harbor.yml`, `sudo ./prepare`, `sudo docker compose up -d` |
| Disk đầy | Chạy Garbage Collection trong UI (Admin → GC), hoặc xoá log: `sudo docker exec -u root harbor-jobservice rm -rf /var/log/jobs/*` |
| Cài lại từ đầu (giữ image) | `cd /opt/harbor && sudo docker compose down && sudo ./prepare && sudo ./install.sh` |
| Cài lại sạch (xoá image) | `sudo docker compose down -v && sudo rm -rf /data && sudo ./install.sh` |
