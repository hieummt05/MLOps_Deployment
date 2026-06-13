#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"

CLUSTER_NAME="${CLUSTER_NAME:-emotionops}"
K8S_NAMESPACE="${K8S_NAMESPACE:-mlops-sentiment}"
AIRFLOW_NAMESPACE="${AIRFLOW_NAMESPACE:-airflow}"
ARGOCD_NAMESPACE="${ARGOCD_NAMESPACE:-argocd}"
HARBOR_NAMESPACE="${HARBOR_NAMESPACE:-harbor}"
JQ_VERSION="${JQ_VERSION:-1.7.1}"
NODEPORT_MAPPINGS=(
  "30002:30002@loadbalancer" # Harbor HTTP
  "30003:30003@loadbalancer" # Harbor HTTPS
  "30050:30050@loadbalancer" # MLflow
  "30080:30080@loadbalancer" # Airflow
  "30081:30081@loadbalancer" # ArgoCD HTTP
  "30443:30443@loadbalancer" # ArgoCD HTTPS
  "30088:30088@loadbalancer" # Backend API
  "32388:32388@loadbalancer" # Frontend
  "32621:32621@loadbalancer" # Evidently UI
  "32698:32698@loadbalancer" # Evidently API
)

log() { printf '[setup] %s\n' "$*"; }
warn() { printf '[setup] warning: %s\n' "$*" >&2; }

have() { command -v "$1" >/dev/null 2>&1; }

ensure_jq() {
  if have jq; then
    log "jq already installed: $(jq --version)"
    return
  fi

  mkdir -p "$HOME/.local/bin"
  local os arch url
  os="linux"
  arch="amd64"
  url="https://github.com/jqlang/jq/releases/download/jq-${JQ_VERSION}/jq-${os}-${arch}"

  log "installing jq to $HOME/.local/bin"
  curl -fsSL "$url" -o "$HOME/.local/bin/jq"
  chmod +x "$HOME/.local/bin/jq"
  log "jq installed: $(jq --version)"
}

ensure_k3d_cluster() {
  if k3d cluster list 2>/dev/null | awk 'NR>1 && $1=="'"$CLUSTER_NAME"'" {found=1} END {exit !found}'; then
    log "k3d cluster $CLUSTER_NAME already exists"
    return
  fi

  log "creating k3d cluster $CLUSTER_NAME"
  k3d cluster create "$CLUSTER_NAME" \
    --servers 1 \
    --agents 1 \
    --wait \
    -p "443:443@loadbalancer" \
    -p "30002:30002@loadbalancer" \
    -p "30003:30003@loadbalancer" \
    -p "30050:30050@loadbalancer" \
    -p "30080:30080@loadbalancer" \
    -p "30081:30081@loadbalancer" \
    -p "30443:30443@loadbalancer" \
    -p "30088:30088@loadbalancer" \
    -p "32388:32388@loadbalancer" \
    -p "32621:32621@loadbalancer" \
    -p "32698:32698@loadbalancer"
}

ensure_k3d_loadbalancer_ports() {
  local lb_name="k3d-${CLUSTER_NAME}-serverlb"
  local ports
  ports="$(docker ps --format '{{.Names}} {{.Ports}}' | awk -v name="$lb_name" '$1 == name {print substr($0, length(name)+2)}')"

  if [[ "$ports" == *"30080"* && "$ports" == *"30443"* && "$ports" == *"32698"* ]]; then
    log "k3d loadbalancer NodePort mappings already configured"
    return
  fi

  log "adding NodePort mappings to k3d loadbalancer"
  local args=()
  local mapping
  for mapping in "${NODEPORT_MAPPINGS[@]}"; do
    args+=(--port-add "$mapping")
  done
  k3d cluster edit "$CLUSTER_NAME" "${args[@]}"
}

patch_nodeport_services() {
  log "patching services to fixed NodePort values"

  kubectl -n "$AIRFLOW_NAMESPACE" patch svc airflow-api-server --type=json \
    -p='[{"op":"replace","path":"/spec/type","value":"NodePort"},{"op":"add","path":"/spec/ports/0/nodePort","value":30080}]' \
    >/dev/null || true

  kubectl -n "$ARGOCD_NAMESPACE" patch svc argocd-server --type=json \
    -p='[{"op":"replace","path":"/spec/type","value":"NodePort"},{"op":"add","path":"/spec/ports/0/nodePort","value":30081},{"op":"add","path":"/spec/ports/1/nodePort","value":30443}]' \
    >/dev/null || true

  kubectl -n "$K8S_NAMESPACE" patch svc mlflow --type=json \
    -p='[{"op":"replace","path":"/spec/type","value":"NodePort"},{"op":"add","path":"/spec/ports/0/nodePort","value":30050}]' \
    >/dev/null || true

  kubectl -n "$K8S_NAMESPACE" patch svc backend --type=json \
    -p='[{"op":"replace","path":"/spec/type","value":"NodePort"},{"op":"add","path":"/spec/ports/0/nodePort","value":30088}]' \
    >/dev/null || true
}

ensure_namespace() {
  local ns="$1"
  if kubectl get ns "$ns" >/dev/null 2>&1; then
    return
  fi
  kubectl create ns "$ns"
}

ensure_docker_secret() {
  local ns="$1"
  local secret_name="$2"
  local username_var="$3"
  local password_var="$4"
  local username="${!username_var:-}"
  local password="${!password_var:-}"

  if [[ -z "$username" || -z "$password" ]]; then
    warn "skip $secret_name in $ns: missing $username_var or $password_var"
    return 0
  fi

  kubectl -n "$ns" create secret docker-registry "$secret_name" \
    --docker-server=localhost:30002 \
    --docker-username="$username" \
    --docker-password="$password" \
    --dry-run=client -o yaml | kubectl apply -f -
}

ensure_generic_secret_from_env() {
  local ns="$1"
  local secret_name="$2"
  shift 2

  local args=()
  local have_any=0
  local key env_var value
  while [[ $# -gt 0 ]]; do
    key="$1"
    env_var="$2"
    shift 2
    value="${!env_var:-}"
    if [[ -n "$value" ]]; then
      args+=(--from-literal="${key}=${value}")
      have_any=1
    fi
  done

  if [[ $have_any -eq 0 ]]; then
    warn "skip secret $secret_name in $ns: no input env values set"
    return 0
  fi

  kubectl -n "$ns" create secret generic "$secret_name" \
    "${args[@]}" \
    --dry-run=client -o yaml | kubectl apply -f -
}

ensure_airflow() {
  local local_chart="$REPO_ROOT/archive/airflow-1.21.0.tgz"
  local chart_ref="apache-airflow/airflow"

  if [[ -f "$local_chart" ]]; then
    chart_ref="$local_chart"
  else
    if ! helm repo list | awk 'NR>1 && $1=="apache-airflow" {found=1} END {exit !found}'; then
      helm repo add apache-airflow https://airflow.apache.org
    fi
    helm repo update >/dev/null
  fi

  if helm -n "$AIRFLOW_NAMESPACE" status airflow >/dev/null 2>&1; then
    log "airflow release already installed"
    return
  fi

  log "installing airflow to namespace $AIRFLOW_NAMESPACE"
  helm upgrade --install airflow "$chart_ref" \
    -n "$AIRFLOW_NAMESPACE" \
    -f "$REPO_ROOT/dags/custom-values.yaml"
}

ensure_argocd() {
  if ! helm repo list | awk 'NR>1 && $1=="argo" {found=1} END {exit !found}'; then
    helm repo add argo https://argoproj.github.io/argo-helm
  fi
  helm repo update >/dev/null

  if helm -n "$ARGOCD_NAMESPACE" status argocd >/dev/null 2>&1; then
    log "argocd release already installed"
    return
  fi

  log "installing argocd to namespace $ARGOCD_NAMESPACE"
  helm upgrade --install argocd argo/argo-cd \
    -n "$ARGOCD_NAMESPACE" \
    --create-namespace
}

ensure_harbor() {
  if ! helm repo list | awk 'NR>1 && $1=="harbor" {found=1} END {exit !found}'; then
    helm repo add harbor https://helm.goharbor.io
  fi
  helm repo update >/dev/null

  local harbor_url
  harbor_url="http://localhost:30002"

  if helm -n "$HARBOR_NAMESPACE" status harbor >/dev/null 2>&1; then
    log "updating harbor release in namespace $HARBOR_NAMESPACE at $harbor_url"
  else
    log "installing harbor to namespace $HARBOR_NAMESPACE at $harbor_url"
  fi

  helm upgrade --install harbor harbor/harbor \
    -n "$HARBOR_NAMESPACE" \
    --create-namespace \
    --set expose.type=nodePort \
    --set expose.tls.enabled=false \
    --set expose.nodePort.ports.http.nodePort=30002 \
    --set externalURL="$harbor_url" \
    --set harborAdminPassword=Harbor12345

  kubectl -n "$HARBOR_NAMESPACE" rollout status deployment/harbor-core --timeout=180s
  kubectl -n "$HARBOR_NAMESPACE" rollout status deployment/harbor-nginx --timeout=120s

  local project_code
  project_code="$(curl -s -u admin:Harbor12345 -o /dev/null -w '%{http_code}' "$harbor_url/api/v2.0/projects/mlops" || true)"
  if [[ "$project_code" == "404" ]]; then
    log "creating harbor project mlops"
    curl -sS -u admin:Harbor12345 \
      -H 'Content-Type: application/json' \
      -X POST "$harbor_url/api/v2.0/projects" \
      -d '{"project_name":"mlops","public":false}' >/dev/null
  fi
}

apply_app_manifests() {
  log "applying repo manifests"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/collector.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/evidently-deployment.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/hpa.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/ingress.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/mlflow.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/monitoring-service.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/rabbitmq.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/redis.yaml"
  kubectl apply -n "$K8S_NAMESPACE" -f "$REPO_ROOT/k8s/spotify-app.yaml"
  kubectl apply -f "$REPO_ROOT/argocd/application.yaml"
}

patch_local_model_pull_policy() {
  local deployments=(model-service model-standard model-pro model-premium model-vip)
  for deploy in "${deployments[@]}"; do
    if kubectl -n "$K8S_NAMESPACE" get deploy "$deploy" >/dev/null 2>&1; then
      kubectl -n "$K8S_NAMESPACE" patch deploy "$deploy" \
        --type='json' \
        -p='[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"IfNotPresent"}]' \
        >/dev/null
    fi
  done
}

main() {
  ensure_jq
  ensure_k3d_cluster
  ensure_k3d_loadbalancer_ports

  ensure_namespace "$AIRFLOW_NAMESPACE"
  ensure_namespace "$K8S_NAMESPACE"
  ensure_namespace "$ARGOCD_NAMESPACE"
  ensure_namespace "$HARBOR_NAMESPACE"

  ensure_docker_secret "$AIRFLOW_NAMESPACE" "harbor-secret" "HARBOR_USERNAME" "HARBOR_PASSWORD"
  ensure_docker_secret "$K8S_NAMESPACE" "harbor-secret" "HARBOR_USERNAME" "HARBOR_PASSWORD"

  ensure_generic_secret_from_env "$AIRFLOW_NAMESPACE" "train-secrets" \
    "GITHUB_TOKEN" "GITHUB_TOKEN" \
    "DAGSHUB_TOKEN" "DAGSHUB_TOKEN"

  ensure_generic_secret_from_env "$AIRFLOW_NAMESPACE" "aws-creds" \
    "AWS_ACCESS_KEY_ID" "AWS_ACCESS_KEY_ID" \
    "AWS_SECRET_ACCESS_KEY" "AWS_SECRET_ACCESS_KEY" \
    "AWS_DEFAULT_REGION" "AWS_DEFAULT_REGION"

  ensure_generic_secret_from_env "$K8S_NAMESPACE" "github-secret" \
    "GITHUB_TOKEN" "GITHUB_TOKEN"

  if [[ -n "${DAGSHUB_USERNAME:-}" || -n "${DAGSHUB_PASSWORD:-}" || -n "${DAGSHUB_TOKEN:-}" ]]; then
    local dagshub_password="${DAGSHUB_PASSWORD:-${DAGSHUB_TOKEN:-}}"
    kubectl -n "$K8S_NAMESPACE" create secret generic dagshub-secret \
      --from-literal="DAGSHUB_USERNAME=${DAGSHUB_USERNAME:-}" \
      --from-literal="DAGSHUB_PASSWORD=${dagshub_password:-}" \
      --dry-run=client -o yaml | kubectl apply -f -
  else
    warn "skip dagshub-secret in $K8S_NAMESPACE: missing DAGSHUB_USERNAME and DAGSHUB_PASSWORD/TOKEN"
  fi

  ensure_airflow
  ensure_argocd
  ensure_harbor
  apply_app_manifests
  patch_nodeport_services
  patch_local_model_pull_policy

  log "done"
  log "next: verify airflow pods, argocd sync, and runner labels"
}

main "$@"
