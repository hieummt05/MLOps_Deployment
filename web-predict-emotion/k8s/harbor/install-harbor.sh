#!/usr/bin/env bash
set -euo pipefail

CTX="${KCTX:-k3d-emotionops}"
NS="${HARBOR_NAMESPACE:-harbor}"
ROOT="$(cd "$(dirname "$0")" && pwd)"

helm repo add harbor https://helm.goharbor.io >/dev/null
helm repo update harbor >/dev/null

kubectl --context "$CTX" create namespace "$NS" --dry-run=client -o yaml | kubectl --context "$CTX" apply -f -
helm --kube-context "$CTX" upgrade --install harbor harbor/harbor \
  --namespace "$NS" \
  --values "$ROOT/values-local.yaml" \
  --wait \
  --timeout 15m

echo
echo "Harbor URL: http://localhost:8083"
echo "Username: admin"
echo "Password: Harbor12345"
echo
echo "Create project once in UI: mlops"
echo "Docker login:"
echo "  docker login localhost:8083 -u admin -p Harbor12345"
