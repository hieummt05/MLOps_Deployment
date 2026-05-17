#!/usr/bin/env bash
# Bootstrap app stack lên cụm k3d local. Script này dùng image local import,
# còn pipeline GitHub Actions sẽ build/push image lên Harbor.
set -euo pipefail

CLUSTER="${CLUSTER:-emotionops}"
CTX="${KCTX:-k3d-$CLUSTER}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
REPO_ROOT="$(cd "$ROOT/.." && pwd)"

KCTL=(kubectl --context "$CTX")

"$ROOT/k8s/local/create-k3d-cluster.sh"

echo "Build local images..."
docker build -t emotionops/frontend:dev          -f "$ROOT/frontend/Dockerfile"          "$ROOT/frontend"
docker build -t emotionops/backend:dev           -f "$ROOT/backend/Dockerfile"           "$ROOT/backend"
docker build -t emotionops/evidently-service:dev -f "$ROOT/evidently-service/Dockerfile" "$ROOT/evidently-service"
docker build -t emotionops/mlflow-server:dev     -f "$ROOT/mlflow-server/Dockerfile"     "$ROOT/mlflow-server"
docker build -t emotionops/model-service:dev     -f "$REPO_ROOT/model/Dockerfile.serve"  "$REPO_ROOT/model"

if [ -f "$REPO_ROOT/crawler/Dockerfile" ]; then
  docker build -t emotionops/crawler:dev -f "$REPO_ROOT/crawler/Dockerfile" "$REPO_ROOT/crawler"
else
  docker tag emotionops/backend:dev emotionops/crawler:dev
fi

k3d image import \
  emotionops/frontend:dev \
  emotionops/backend:dev \
  emotionops/evidently-service:dev \
  emotionops/mlflow-server:dev \
  emotionops/model-service:dev \
  emotionops/crawler:dev \
  -c "$CLUSTER"

"${KCTL[@]}" apply -f "$ROOT/k8s/namespace.yaml"
"${KCTL[@]}" apply -f "$ROOT/k8s/storage.yaml"

# Render app manifests: đổi image, bỏ imagePullSecrets, bỏ secretRef bắt buộc.
TMP=$(mktemp)
sed -e 's|[0-9.]*:[0-9]*/mlops/frontend:[A-Za-z0-9_.-]*|emotionops/frontend:dev|g' \
    -e 's|[0-9.]*:[0-9]*/mlops/backend:[A-Za-z0-9_.-]*|emotionops/backend:dev|g' \
    -e 's|[0-9.]*:[0-9]*/mlops/model-service:[A-Za-z0-9_.-]*|emotionops/model-service:dev|g' \
    -e 's|[0-9.]*:[0-9]*/mlops/crawler:[A-Za-z0-9_.-]*|emotionops/crawler:dev|g' \
    -e 's|imagePullPolicy: IfNotPresent|imagePullPolicy: Never|g' \
    "$ROOT/k8s/spotify-app.yaml" \
  | awk '
      # Bỏ block imagePullSecrets (header + 1 list item) và envFrom (header + 1 list item).
      # Áp dụng cho cả 2 indent: Deployment (6 spaces) và CronJob/jobTemplate (10 spaces).
      /^      imagePullSecrets:$/      { skip=1; next }
      /^          imagePullSecrets:$/  { skip=1; next }
      /^          envFrom:$/           { skip=1; next }
      skip>0 { skip--; next }
      { print }
    ' > "$TMP"

"${KCTL[@]}" apply -f "$TMP"
TMP_EVIDENTLY=$(mktemp)
sed -e 's|[0-9.]*:[0-9]*/mlops/evidently-service:[A-Za-z0-9_.-]*|emotionops/evidently-service:dev|g' \
    -e 's|imagePullPolicy: IfNotPresent|imagePullPolicy: Never|g' \
    "$ROOT/k8s/evidently.yaml" \
  | awk '
      /^      imagePullSecrets:$/ { skip=1; next }
      skip>0 { skip--; next }
      { print }
    ' > "$TMP_EVIDENTLY"
"${KCTL[@]}" apply -f "$TMP_EVIDENTLY"
"${KCTL[@]}" apply -f "$ROOT/k8s/ingress.yaml"
"${KCTL[@]}" apply -f "$ROOT/k8s/hpa.yaml"

rm -f "$TMP"
rm -f "$TMP_EVIDENTLY"

echo
echo "Đợi pod ready..."
"${KCTL[@]}" -n mlops-sentiment wait --for=condition=available deploy/frontend deploy/backend deploy/model-service --timeout=120s || true
"${KCTL[@]}" -n mlops-sentiment get all,ingress,hpa

echo
echo "Add to /etc/hosts: 127.0.0.1 emotionops.local"
echo "Frontend: http://emotionops.local:8088"
echo "Backend health: kubectl --context $CTX -n mlops-sentiment port-forward svc/backend 8000:8000"
