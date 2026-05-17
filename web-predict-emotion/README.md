# Web Predict Emotion

This folder is the active web application workspace.

Contents:

- `backend/`: API gateway for auth, prediction, dataset upload, DVC tracking, GitHub Actions dispatch.
- `frontend/`: static customer/admin UI.
- `evidently-service/`: prediction collector and Evidently drift report service.
- `mlflow-server/`: custom MLflow server image.
- `k8s/`: app, MLflow, Evidently, Harbor, and local k3d scripts.
- `argocd/`: ArgoCD Application manifest.

## Local k3d Deployment

Run from repo root:

```bash
cd "/home/administrator/HK2_2025-2026/Đồ án chuyên ngành"

bash web-predict-emotion/k8s/local/create-k3d-cluster.sh
bash web-predict-emotion/k8s/local/bootstrap.sh
bash web-predict-emotion/k8s/local/mlflow-bootstrap.sh
```

Open the app through k3d load balancer:

```text
Add hosts: 127.0.0.1 emotionops.local mlflow.emotionops.local minio.emotionops.local
Frontend: http://emotionops.local:8088
Backend port-forward: kubectl --context k3d-emotionops -n mlops-sentiment port-forward svc/backend 8000:8000
MLflow UI: kubectl --context k3d-emotionops -n mlflow port-forward svc/mlflow 5000:5000
Evidently: kubectl --context k3d-emotionops -n mlops-sentiment port-forward svc/evidently-ui 8086:8086
```

## Local Harbor

```bash
bash web-predict-emotion/k8s/harbor/install-harbor.sh
docker login localhost:8083 -u admin -p Harbor12345
```

Create project `mlops` in the Harbor UI. Then set GitHub Actions variables and secrets:

- variables: `HARBOR_HOST=localhost:8083`, `HARBOR_PROJECT=mlops`
- secrets: `HARBOR_USERNAME=admin`, `HARBOR_PASSWORD=Harbor12345`

Create image-pull and workflow-dispatch secrets:

```bash
kubectl --context k3d-emotionops -n mlops-sentiment create secret docker-registry harbor-creds \
  --docker-server=localhost:8083 \
  --docker-username=admin \
  --docker-password=Harbor12345

kubectl --context k3d-emotionops -n mlops-sentiment create secret generic github-actions-token \
  --from-literal=token=<github_pat_with_actions_write>
```

## CI/CD Flow

1. Customer enters a comment in the frontend.
2. Backend calls `model-service`, returns label/probabilities, and sends prediction events to Evidently.
3. Customer uploads a CSV dataset.
4. Backend stores it in the runtime PVC, runs quality checks, tracks it with DVC local cache, and dispatches `.github/workflows/train-and-promote.yaml`.
5. GitHub Actions builds `model-trainer`, pushes to Harbor, starts a Kubernetes training Job, logs/registers/promotes the model in MLflow, then restarts `model-service`.
6. `.github/workflows/ci.yaml` builds service images, pushes to Harbor, and updates the `deploy` branch manifests.
7. ArgoCD watches `web-predict-emotion/k8s` on branch `deploy` and syncs the cluster.
