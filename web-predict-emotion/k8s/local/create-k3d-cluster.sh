#!/usr/bin/env bash
set -euo pipefail

CLUSTER="${CLUSTER:-emotionops}"
ROOT="$(cd "$(dirname "$0")" && pwd)"

if k3d cluster list "$CLUSTER" >/dev/null 2>&1; then
  echo "Cluster $CLUSTER already exists."
  exit 0
fi

k3d cluster create "$CLUSTER" \
  --servers 1 \
  --agents 1 \
  --api-port 6550 \
  --port "8088:80@loadbalancer" \
  --port "8443:443@loadbalancer" \
  --port "8083:30083@server:0" \
  --registry-config "$ROOT/registries.yaml"

kubectl config use-context "k3d-$CLUSTER"

echo
echo "Created context: k3d-$CLUSTER"
echo "Ingress HTTP: http://localhost:8088"
echo "Harbor NodePort: http://localhost:8083 after installing Harbor"
