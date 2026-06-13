#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

NAMESPACE="${NAMESPACE:-mlops}"
HARBOR_HOST="${HARBOR_HOST:-192.168.125.135:8083}"
HARBOR_PROJECT="${HARBOR_PROJECT:-mlops}"
MODEL_SERVICE_TAG="${MODEL_SERVICE_TAG:-week6-redeploy}"
EVIDENTLY_TAG="${EVIDENTLY_TAG:-0.7.21}"
KUBECONFIG_PATH="${KUBECONFIG:-/home/administrator/kubeconfig}"
OLD_PROJECT_ROOT="${OLD_PROJECT_ROOT:-/home/administrator/HK2_2025-2026/Đồ án chuyên ngành}"
PYTHON_BIN="${PYTHON_BIN:-python}"
DEPLOY_TARGET="${DEPLOY_TARGET:-auto}"
K3D_BIN="${K3D_BIN:-k3d}"
K3D_CLUSTER_NAME="${K3D_CLUSTER_NAME:-mlops-week6-redeploy}"
K3D_HOST_MLFLOW_PORT="${K3D_HOST_MLFLOW_PORT:-31080}"
K3D_HOST_MODEL_PORT="${K3D_HOST_MODEL_PORT:-31081}"
K3D_HOST_EVIDENTLY_PORT="${K3D_HOST_EVIDENTLY_PORT:-31090}"
EVIDENTLY_WORKSPACE_LOCAL="${EVIDENTLY_WORKSPACE_LOCAL:-evidently_workspace_local}"
EVIDENTLY_SYNC_TO_POD="${EVIDENTLY_SYNC_TO_POD:-1}"

DEPLOY_MLFLOW="${DEPLOY_MLFLOW:-1}"
DEPLOY_EVIDENTLY="${DEPLOY_EVIDENTLY:-1}"
DEPLOY_MODEL_SERVICE="${DEPLOY_MODEL_SERVICE:-1}"
RESTORE_MISSING_ARTIFACTS="${RESTORE_MISSING_ARTIFACTS:-1}"
PUSH_MONITORING="${PUSH_MONITORING:-0}"
RUN_SMOKE_TESTS="${RUN_SMOKE_TESTS:-1}"
SKIP_PREFLIGHT="${SKIP_PREFLIGHT:-0}"

MODEL_IMAGE="${HARBOR_HOST}/${HARBOR_PROJECT}/model-service:${MODEL_SERVICE_TAG}"
EVIDENTLY_IMAGE="${HARBOR_HOST}/${HARBOR_PROJECT}/evidently-ui:${EVIDENTLY_TAG}"
TMP_DIR="$(mktemp -d)"
ACTIVE_TARGET="k3s"
MODEL_RUNTIME_IMAGE="${MODEL_IMAGE}"
EVIDENTLY_RUNTIME_IMAGE="${EVIDENTLY_IMAGE}"

cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

log() {
  printf '\n[%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$*"
}

check_tcp() {
  local host="$1"
  local port="$2"
  timeout 5 bash -lc "</dev/tcp/${host}/${port}" >/dev/null 2>&1
}

curl_status_with_retry() {
  local label="$1"
  local url="$2"
  local attempts="${3:-30}"
  local status=""

  for _ in $(seq 1 "${attempts}"); do
    status="$(curl -fsS -o /dev/null -w "%{http_code}" "${url}" 2>/dev/null || true)"
    if [[ "${status}" =~ ^2|3 ]]; then
      echo "${label} HTTP ${status}"
      return 0
    fi
    sleep 2
  done

  echo "ERROR: ${label} did not become ready at ${url}; last HTTP status=${status:-none}" >&2
  return 1
}

require_command() {
  command -v "$1" >/dev/null || {
    echo "ERROR: missing required command: $1" >&2
    exit 1
  }
}

require_file() {
  [[ -f "$1" ]] || {
    echo "ERROR: missing required file: $1" >&2
    exit 1
  }
}

copy_if_missing() {
  local src="$1"
  local dst="$2"
  if [[ -f "${dst}" ]]; then
    return
  fi
  if [[ ! -f "${src}" ]]; then
    echo "ERROR: missing ${dst}, and fallback source is unavailable: ${src}" >&2
    exit 1
  fi
  mkdir -p "$(dirname "${dst}")"
  cp -p "${src}" "${dst}"
  echo "restored missing artifact: ${dst}"
}

restore_missing_artifacts() {
  if [[ "${RESTORE_MISSING_ARTIFACTS}" != "1" ]]; then
    return
  fi

  copy_if_missing \
    "${OLD_PROJECT_ROOT}/deployment/current/models/sentiment/model.joblib" \
    "deployment/current/models/sentiment/model.joblib"
  copy_if_missing \
    "${OLD_PROJECT_ROOT}/deployment/current/models/user_need/model.joblib" \
    "deployment/current/models/user_need/model.joblib"
  copy_if_missing \
    "${OLD_PROJECT_ROOT}/deployment/current/DEPLOYMENT_ARTIFACTS.md" \
    "deployment/current/DEPLOYMENT_ARTIFACTS.md"
  copy_if_missing \
    "${OLD_PROJECT_ROOT}/deployment/current/reports/deployment_hybrid_selection_2026-03-29.md" \
    "deployment/current/reports/deployment_hybrid_selection_2026-03-29.md"
  copy_if_missing \
    "${OLD_PROJECT_ROOT}/deployment/current/reports/google_play_reviews_finalization_v5_sentiment500.md" \
    "deployment/current/reports/google_play_reviews_finalization_v5_sentiment500.md"
}

verify_artifacts() {
  log "Verify deployment/current artifacts"
  restore_missing_artifacts
  require_file "deployment/current/DEPLOYMENT_ARTIFACTS.md"
  require_file "deployment/current/models/sentiment/model.joblib"
  require_file "deployment/current/models/user_need/model.joblib"
  sed -n '1,80p' deployment/current/DEPLOYMENT_ARTIFACTS.md
}

preflight() {
  if [[ "${SKIP_PREFLIGHT}" == "1" ]]; then
    log "Skip preflight checks"
    return
  fi

  log "Preflight: local commands"
  require_command docker
  require_command kubectl
  require_command curl
  docker info >/dev/null

  if [[ "${DEPLOY_MLFLOW}" == "1" ]]; then
    require_command helm
  fi

  if [[ "${DEPLOY_TARGET}" == "k3d" ]]; then
    setup_k3d_fallback
    return
  fi

  if [[ "${DEPLOY_TARGET}" != "auto" && "${DEPLOY_TARGET}" != "k3s" ]]; then
    echo "ERROR: DEPLOY_TARGET must be one of: auto, k3s, k3d." >&2
    exit 1
  fi

  local harbor_host_only="${HARBOR_HOST%:*}"
  local harbor_port_only="${HARBOR_HOST##*:}"

  log "Preflight: Harbor ${HARBOR_HOST}"
  if ! check_tcp "${harbor_host_only}" "${harbor_port_only}"; then
    if [[ "${DEPLOY_TARGET}" == "auto" ]]; then
      echo "WARN: Harbor is not reachable at ${HARBOR_HOST}; switching to k3d fallback." >&2
      setup_k3d_fallback
      return
    fi
    echo "ERROR: Harbor is not reachable at ${HARBOR_HOST}." >&2
    echo "Start Harbor on the old host or set HARBOR_HOST=<IP>:8083." >&2
    exit 1
  fi

  log "Preflight: Kubernetes ${KUBECONFIG_PATH}"
  if ! KUBECONFIG="${KUBECONFIG_PATH}" kubectl get nodes -o wide --request-timeout=8s; then
    if [[ "${DEPLOY_TARGET}" == "auto" ]]; then
      echo "WARN: K3s is not reachable with ${KUBECONFIG_PATH}; switching to k3d fallback." >&2
      setup_k3d_fallback
      return
    fi
    exit 1
  fi
}

setup_k3d_fallback() {
  ACTIVE_TARGET="k3d"
  MODEL_RUNTIME_IMAGE="local/model-service:${MODEL_SERVICE_TAG}"
  EVIDENTLY_RUNTIME_IMAGE="local/evidently-ui:${EVIDENTLY_TAG}"

  if ! command -v "${K3D_BIN}" >/dev/null; then
    if [[ -x "${HOME}/.local/bin/k3d" ]]; then
      K3D_BIN="${HOME}/.local/bin/k3d"
    else
      echo "ERROR: k3d is required for fallback but was not found." >&2
      exit 1
    fi
  fi

  log "Prepare k3d fallback cluster: ${K3D_CLUSTER_NAME}"
  if ! "${K3D_BIN}" cluster list "${K3D_CLUSTER_NAME}" >/dev/null 2>&1; then
    "${K3D_BIN}" cluster create "${K3D_CLUSTER_NAME}" \
      --servers 1 \
      --agents 0 \
      -p "${K3D_HOST_MLFLOW_PORT}:30080@server:0" \
      -p "${K3D_HOST_MODEL_PORT}:30081@server:0" \
      -p "${K3D_HOST_EVIDENTLY_PORT}:30090@server:0"
  fi

  KUBECONFIG_PATH="$("${K3D_BIN}" kubeconfig write "${K3D_CLUSTER_NAME}")"
  export KUBECONFIG="${KUBECONFIG_PATH}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl get nodes -o wide --request-timeout=20s
}

deploy_mlflow() {
  if [[ "${DEPLOY_MLFLOW}" != "1" ]]; then
    log "Skip MLflow deploy"
    return
  fi

  log "Deploy MLflow via Helm"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl create namespace "${NAMESPACE}" --dry-run=client -o yaml \
    | KUBECONFIG="${KUBECONFIG_PATH}" kubectl apply -f -
  helm repo add bitnami https://charts.bitnami.com/bitnami >/dev/null 2>&1 || true
  helm repo update bitnami
  KUBECONFIG="${KUBECONFIG_PATH}" helm upgrade --install mlflow bitnami/mlflow \
    --namespace "${NAMESPACE}" \
    -f k8s/mlflow/values.yaml \
    --wait --timeout 15m
}

build_push_model_service() {
  if [[ "${DEPLOY_MODEL_SERVICE}" != "1" ]]; then
    log "Skip model-service deploy"
    return
  fi

  log "Build model-service image: ${MODEL_IMAGE}"
  docker build -f model_service/Dockerfile -t "${MODEL_RUNTIME_IMAGE}" .

  if [[ "${ACTIVE_TARGET}" == "k3d" ]]; then
    log "Import model-service image into k3d"
    "${K3D_BIN}" image import "${MODEL_RUNTIME_IMAGE}" -c "${K3D_CLUSTER_NAME}"
  else
    log "Push model-service image"
    docker push "${MODEL_IMAGE}"
  fi
}

deploy_model_service() {
  if [[ "${DEPLOY_MODEL_SERVICE}" != "1" ]]; then
    return
  fi

  log "Deploy model-service to Kubernetes"
  local rendered="${TMP_DIR}/model-service.yaml"
  sed "s|image: .*model-service:.*|image: ${MODEL_RUNTIME_IMAGE}|" \
    k8s/model-service/deployment.yaml > "${rendered}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl apply -f "${rendered}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl rollout status deployment/model-service \
    -n "${NAMESPACE}" --timeout=180s
}

build_push_evidently() {
  if [[ "${DEPLOY_EVIDENTLY}" != "1" ]]; then
    log "Skip Evidently deploy"
    return
  fi

  log "Build Evidently image: ${EVIDENTLY_IMAGE}"
  docker build -f k8s/evidently/Dockerfile -t "${EVIDENTLY_RUNTIME_IMAGE}" .

  if [[ "${ACTIVE_TARGET}" == "k3d" ]]; then
    log "Import Evidently image into k3d"
    "${K3D_BIN}" image import "${EVIDENTLY_RUNTIME_IMAGE}" -c "${K3D_CLUSTER_NAME}"
  else
    log "Push Evidently image"
    docker push "${EVIDENTLY_IMAGE}"
  fi
}

deploy_evidently() {
  if [[ "${DEPLOY_EVIDENTLY}" != "1" ]]; then
    return
  fi

  log "Deploy Evidently to Kubernetes"
  local rendered="${TMP_DIR}/evidently.yaml"
  sed "s|image: .*evidently-ui:.*|image: ${EVIDENTLY_RUNTIME_IMAGE}|" \
    k8s/evidently/deployment.yaml > "${rendered}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl apply -f "${rendered}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl rollout status deployment/evidently \
    -n "${NAMESPACE}" --timeout=10m
}

push_monitoring() {
  if [[ "${PUSH_MONITORING}" != "1" ]]; then
    log "Skip MLflow/Evidently data push"
    return
  fi

  if ! "${PYTHON_BIN}" - <<'PY' >/dev/null 2>&1
import evidently
import mlflow
import pandas
PY
  then
    local old_python="${OLD_PROJECT_ROOT}/.mlops-venv/bin/python"
    if [[ -x "${old_python}" ]]; then
      PYTHON_BIN="${old_python}"
      echo "Using fallback Python for monitoring: ${PYTHON_BIN}"
    else
      echo "ERROR: PUSH_MONITORING=1 requires mlflow, evidently, and pandas." >&2
      echo "Install them for ${PYTHON_BIN}, or set PYTHON_BIN to a prepared virtualenv." >&2
      exit 1
    fi
  fi

  local node_ip
  if [[ "${ACTIVE_TARGET}" == "k3d" ]]; then
    node_ip="127.0.0.1"
  else
    node_ip="$(KUBECONFIG="${KUBECONFIG_PATH}" kubectl get nodes \
      -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')"
  fi

  log "Push current deployment runs to MLflow"
  "${PYTHON_BIN}" scripts/log_current_deployment_to_mlflow.py \
    --project-root . \
    --fallback-root "${OLD_PROJECT_ROOT}" \
    --tracking-uri "http://${node_ip}:$(mlflow_host_port)" \
    --experiment "momo-current-deployment"

  log "Build local Evidently workspace snapshot"
  "${PYTHON_BIN}" scripts/push_current_deployment_to_evidently.py \
    --project-root . \
    --fallback-root "${OLD_PROJECT_ROOT}" \
    --workspace "${EVIDENTLY_WORKSPACE_LOCAL}"

  sync_evidently_workspace_to_pod
}

sync_evidently_workspace_to_pod() {
  if [[ "${EVIDENTLY_SYNC_TO_POD}" != "1" ]]; then
    return
  fi

  local evidently_pod
  evidently_pod="$(KUBECONFIG="${KUBECONFIG_PATH}" kubectl get pod -n "${NAMESPACE}" \
    -l app=evidently \
    -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)"

  if [[ -z "${evidently_pod}" ]]; then
    echo "WARN: Evidently pod not found; local workspace remains at ${EVIDENTLY_WORKSPACE_LOCAL}." >&2
    return
  fi

  log "Sync Evidently workspace into pod ${evidently_pod}"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl exec -n "${NAMESPACE}" "${evidently_pod}" -- \
    sh -c 'mkdir -p /var/lib/evidently/workspace'
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl cp \
    "${EVIDENTLY_WORKSPACE_LOCAL}/." \
    "${NAMESPACE}/${evidently_pod}:/var/lib/evidently/workspace"
}

smoke_tests() {
  if [[ "${RUN_SMOKE_TESTS}" != "1" ]]; then
    log "Skip smoke tests"
    return
  fi

  log "Kubernetes resources"
  KUBECONFIG="${KUBECONFIG_PATH}" kubectl get pods,svc,pvc -n "${NAMESPACE}" -o wide

  local node_ip
  if [[ "${ACTIVE_TARGET}" == "k3d" ]]; then
    node_ip="127.0.0.1"
  else
    node_ip="$(KUBECONFIG="${KUBECONFIG_PATH}" kubectl get nodes \
      -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')"
  fi

  log "Smoke test model-service"
  curl -fsS "http://${node_ip}:$(model_host_port)/health"
  echo
  curl -fsS -X POST "http://${node_ip}:$(model_host_port)/predict" \
    -H 'Content-Type: application/json' \
    -d '{"text":"Ứng dụng bị lỗi, đăng nhập không được"}'
  echo

  log "Smoke test UIs"
  curl_status_with_retry "MLflow" "http://${node_ip}:$(mlflow_host_port)/"
  curl_status_with_retry "Evidently" "http://${node_ip}:$(evidently_host_port)/"
}

mlflow_host_port() {
  [[ "${ACTIVE_TARGET}" == "k3d" ]] && echo "${K3D_HOST_MLFLOW_PORT}" || echo "30080"
}

model_host_port() {
  [[ "${ACTIVE_TARGET}" == "k3d" ]] && echo "${K3D_HOST_MODEL_PORT}" || echo "30081"
}

evidently_host_port() {
  [[ "${ACTIVE_TARGET}" == "k3d" ]] && echo "${K3D_HOST_EVIDENTLY_PORT}" || echo "30090"
}

main() {
  verify_artifacts
  preflight
  deploy_mlflow
  build_push_evidently
  deploy_evidently
  build_push_model_service
  deploy_model_service
  push_monitoring
  smoke_tests

  log "Week 6 redeploy completed"
  if [[ "${ACTIVE_TARGET}" == "k3d" ]]; then
    echo "Target:        k3d/${K3D_CLUSTER_NAME}"
    echo "Model service: http://127.0.0.1:${K3D_HOST_MODEL_PORT}"
    echo "MLflow:        http://127.0.0.1:${K3D_HOST_MLFLOW_PORT}"
    echo "Evidently:     http://127.0.0.1:${K3D_HOST_EVIDENTLY_PORT}"
  else
    echo "Target:        k3s"
    echo "Model service: http://<NODE_IP>:30081"
    echo "MLflow:        http://<NODE_IP>:30080"
    echo "Evidently:     http://<NODE_IP>:30090"
  fi
}

main "$@"
