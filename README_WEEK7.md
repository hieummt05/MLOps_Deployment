# Week 7 — GitOps + Ingress + HPA + Auto-Train Pipeline

Deliverable Week 7 dưới dạng source-of-truth nằm trong git.
ArgoCD pull về và apply, không thao tác `kubectl apply` thủ công nữa.

## Trạng thái xác nhận

- ✅ 5 image build sạch trên Docker (`spotify/{frontend,backend,model-service,crawler,model-trainer}:dev`)
- ✅ `docker compose up` — frontend/backend/model-service `(healthy)`, gateway → model `/api/predict` trả về JSON đúng (dùng baseline joblib từ Week 3 qua `LOCAL_MODEL_PATH`)
- ✅ Cụm `k3d-mlops-week7` (1 server + 1 agent), Nginx Ingress + ArgoCD + metrics-server đã cài
- ✅ Apply manifest qua `bash k8s/local/bootstrap.sh` — 4 service `Running`
- ✅ Ingress route `/api/health` → 200, `/model/health` → 200, `/` → 200 (Streamlit), tất cả qua host header `spotify-mlops.local`
- ✅ HPA scale: dùng load gen 8 vòng `wget -qO- http://backend:8000/health`, backend từ `cpu=2%/1 pod` lên `cpu=265%/3 pod` trong ~30s đúng giới hạn `maxReplicas=3`

## Cấu trúc

```
frontend/                    # Streamlit UI, cổng 8501
backend/                     # FastAPI gateway, cổng 8000, prefix /api
model/
  server.py + Dockerfile.serve     # Model service, kéo model từ MLflow Registry
  train.py  + Dockerfile.train     # Training job (DAG Airflow gọi)
  dataset/                          # Dataset huấn luyện (DVC quản lý)
crawler/                     # google-play-scraper job
k8s/
  namespace.yaml             # ns mlops-sentiment
  spotify-app.yaml           # Deployment + Service cho 4 service + 2 service Evidently
  ingress.yaml               # spotify-mlops.local → /, /api, /model, /evidently
  hpa.yaml                   # 3 HPA (model 1-5/50, backend 1-3/70, frontend 1-2/80)
  argocd-application.yaml    # App theo dõi branch deploy
  airflow-rbac.yaml          # RBAC để Airflow tạo training pod
  secrets.example.yaml       # mẫu Secret cho MLflow/DagsHub
airflow/dags/
  spotify_train_dag.py       # KubernetesPodOperator, pod tự xoá khi xong
.github/workflows/
  ci.yaml                    # Build app khi 4 service đổi → bump SHA → push deploy
  train-trigger.yaml         # Build trainer + inject DAG + trigger khi model/ đổi
```

## Local sandbox (đã chạy thành công)

Khi muốn xem cả stack chạy thật trong WSL không cần Harbor/DagsHub:

```bash
# 1. build images
docker build -t spotify/frontend:dev      -f frontend/Dockerfile      frontend
docker build -t spotify/backend:dev       -f backend/Dockerfile       backend
docker build -t spotify/model-service:dev -f model/Dockerfile.serve   model
docker build -t spotify/crawler:dev       -f crawler/Dockerfile       crawler

# 2a. quick test bằng compose
LOCAL_MODEL_PATH=/models/baselines/sentiment/model.joblib docker compose up

# 2b. hoặc chạy trên k3d
k3d cluster create mlops-week7 --servers 1 --agents 1 \
    --port "8088:80@loadbalancer" --port "8443:443@loadbalancer" \
    --api-port 6550 --k3s-arg '--disable=traefik@server:0'
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.11.3/deploy/static/provider/cloud/deploy.yaml
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json \
   -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
k3d image import spotify/{frontend,backend,model-service,crawler}:dev -c mlops-week7
bash k8s/local/bootstrap.sh

# 3. test
curl -H "Host: spotify-mlops.local" http://localhost:8088/api/health
curl -H "Host: spotify-mlops.local" http://localhost:8088/model/health

# 4. test HPA scale
kubectl -n mlops-sentiment run loadgen --image=busybox --restart=Never -it --rm -- \
   /bin/sh -c "for i in \$(seq 1 8); do (while true; do wget -qO- http://backend:8000/health > /dev/null; done) & done; sleep 90"
kubectl -n mlops-sentiment get hpa -w
```

## Bootstrap production (1 lần)

Chạy trên cụm K3s/K8s đã có Nginx Ingress, ArgoCD, Airflow, metrics-server, Harbor:

```bash
# 1. Namespace + RBAC + Secret
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/airflow-rbac.yaml

kubectl -n mlops-sentiment create secret generic mlflow-credentials \
  --from-literal=MLFLOW_TRACKING_USERNAME=<dagshub_user> \
  --from-literal=MLFLOW_TRACKING_PASSWORD=<dagshub_token>

kubectl -n mlops-sentiment create secret docker-registry harbor-creds \
  --docker-server=192.168.125.135:8083 \
  --docker-username=<u> --docker-password=<p>

# 2. ArgoCD Application (đổi REPLACE_OWNER/REPLACE_REPO trong file trước)
kubectl apply -n argocd -f k8s/argocd-application.yaml

# 3. Hosts (máy dev)
echo "<INGRESS_IP> spotify-mlops.local" | sudo tee -a /etc/hosts
```

## Luồng GitOps thường ngày

| Bạn làm | CI làm | ArgoCD làm |
|---|---|---|
| Push thay đổi trong `frontend/`, `backend/`, `model/server.py`, `crawler/` lên `main` | `ci.yaml` build image → push Harbor → bump tag trong `k8s/spotify-app.yaml` → push branch `deploy` | Phát hiện diff → sync `mlops-sentiment` |
| Push thay đổi trong `model/train.py` hoặc `model/dataset/` lên `main` | `train-trigger.yaml` build trainer → inject DAG vào scheduler/processor → `airflow dags trigger spotify_train` | (không liên quan) |

## Test thử Ingress + HPA

```bash
# Ingress
curl -H "Host: spotify-mlops.local" http://<NODE>/api/health
curl -H "Host: spotify-mlops.local" http://<NODE>/model/health

# HPA — bắn tải để xem scale
kubectl -n mlops-sentiment run loadgen --image=busybox --restart=Never -it --rm -- \
  /bin/sh -c "while true; do wget -qO- http://backend:8000/health > /dev/null; done"

kubectl -n mlops-sentiment get hpa -w
kubectl -n mlops-sentiment get pods -w
```

## GitHub Secrets cần có

- `HARBOR_USERNAME`, `HARBOR_PASSWORD` — login Harbor 192.168.125.135:8083
- `GITHUB_TOKEN` mặc định đủ để push branch `deploy` (cùng repo).

## Lưu ý đã pin trong manifest

- Harbor: `192.168.125.135:8083/mlops/<svc>:<sha>`
- Domain: `spotify-mlops.local`
- Routes: `/` → frontend:8501 · `/api` → backend:8000 · `/model` → model-service:8000 · `/evidently` → evidently-ui:8086
- HPA: model 1–5 @ 50%, backend 1–3 @ 70%, frontend 1–2 @ 80%
- Branch GitOps: `deploy`
- Namespace app: `mlops-sentiment` · Namespace Airflow: `airflow`

Nơi để bạn thay sau khi clone:
- `argocd-application.yaml` → `repoURL`
- `model/server.py`, `model/train.py`, `airflow/dags/spotify_train_dag.py` → `MLFLOW_TRACKING_URI` (DagsHub repo của bạn)
- `k8s/spotify-app.yaml` → biến `REPLACE_*_TAG` sẽ được CI tự bump lần đầu tiên
