#!/usr/bin/env bash
# Bootstrap stack lên cụm k3d local — không cần Harbor, không cần DagsHub.
#
#   k3d cluster create mlops-week7 --servers 1 --agents 1 \
#       --port "8088:80@loadbalancer" --port "8443:443@loadbalancer" \
#       --api-port 6550 --k3s-arg '--disable=traefik@server:0'
#
#   docker build -t spotify/frontend:dev      -f frontend/Dockerfile      frontend
#   docker build -t spotify/backend:dev       -f backend/Dockerfile       backend
#   docker build -t spotify/model-service:dev -f model/Dockerfile.serve   model
#   docker build -t spotify/crawler:dev       -f crawler/Dockerfile       crawler
#   k3d image import spotify/{frontend,backend,model-service,crawler}:dev -c mlops-week7
#
#   bash k8s/local/bootstrap.sh
set -euo pipefail

CTX="${KCTX:-k3d-mlops-week7}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

KCTL=(kubectl --context "$CTX")

"${KCTL[@]}" apply -f "$ROOT/k8s/namespace.yaml"

# Render spotify-app.yaml: đổi image, bỏ imagePullSecrets, bỏ envFrom mlflow-credentials
TMP=$(mktemp)
sed -e 's|172.31.130.58:8083/mlops/frontend:[A-Za-z0-9_.-]*|spotify/frontend:dev|g' \
    -e 's|172.31.130.58:8083/mlops/backend:[A-Za-z0-9_.-]*|spotify/backend:dev|g' \
    -e 's|172.31.130.58:8083/mlops/model-service:[A-Za-z0-9_.-]*|spotify/model-service:dev|g' \
    -e 's|172.31.130.58:8083/mlops/crawler:[A-Za-z0-9_.-]*|spotify/crawler:dev|g' \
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
"${KCTL[@]}" apply -f "$ROOT/k8s/ingress.yaml"
"${KCTL[@]}" apply -f "$ROOT/k8s/hpa.yaml"

rm -f "$TMP"

echo
echo "Đợi pod ready..."
"${KCTL[@]}" -n mlops-sentiment wait --for=condition=available deploy/frontend deploy/backend deploy/model-service --timeout=120s || true
"${KCTL[@]}" -n mlops-sentiment get all,ingress,hpa
