#!/usr/bin/env bash
# =============================================================================
# deploy_platform.sh
# Dựng tầng nền MLOps trên Docker Desktop (WSL2):
#   1. Cụm k3d (kèm Traefik có sẵn trong k3s)
#   2. Harbor registry nội bộ  -> localhost:30002/mlops/...
#   3. ArgoCD (GitOps, tự sync k8s/ từ repo)
#   4. harbor-secret cho namespace ứng dụng
#   5. In hướng dẫn gắn GitHub Actions self-hosted runner
#
# Cách dùng:
#   bash scripts/deploy_platform.sh              # chạy tất cả
#   bash scripts/deploy_platform.sh cluster      # chỉ chạy 1 phase
#   PHASE có thể là: prereq | cluster | harbor | argocd | secret | info
#
# Tuỳ biến qua biến môi trường (đều có default):
#   CLUSTER_NAME      (emotionops)
#   K8S_NAMESPACE     (mlops-sentiment)
#   HARBOR_PASSWORD   (Harbor12345)
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"

CLUSTER_NAME="${CLUSTER_NAME:-emotionops}"
K8S_NAMESPACE="${K8S_NAMESPACE:-mlops-sentiment}"
ARGOCD_NAMESPACE="${ARGOCD_NAMESPACE:-argocd}"
HARBOR_NAMESPACE="${HARBOR_NAMESPACE:-harbor}"
HARBOR_USERNAME="${HARBOR_USERNAME:-admin}"
HARBOR_PASSWORD="${HARBOR_PASSWORD:-Harbor12345}"
HARBOR_URL="http://localhost:30002"
REGISTRIES_FILE="/tmp/k3d-registries.yaml"

# --- helpers --------------------------------------------------------------
c_blue="\033[1;34m"; c_grn="\033[1;32m"; c_red="\033[1;31m"; c_rst="\033[0m"
log()   { printf "${c_blue}[platform]${c_rst} %s\n" "$*"; }
ok()    { printf "${c_grn}[  ok  ]${c_rst} %s\n" "$*"; }
err()   { printf "${c_red}[ FAIL ]${c_rst} %s\n" "$*" >&2; }
have()  { command -v "$1" >/dev/null 2>&1; }

# =============================================================================
# PHASE 1: kiểm tra công cụ + docker daemon
# =============================================================================
phase_prereq() {
  log "PHASE prereq: kiểm tra công cụ"
  local missing=0
  for t in docker k3d kubectl helm jq curl; do
    if have "$t"; then ok "$t -> $(command -v "$t")"; else err "thiếu: $t"; missing=1; fi
  done
  if ! docker info >/dev/null 2>&1; then
    err "Docker daemon không kết nối được. Hãy mở Docker Desktop (bật WSL integration)."
    missing=1
  else
    ok "docker daemon chạy được"
  fi
  [[ $missing -eq 0 ]] || { err "Thiếu prerequisite, dừng."; exit 1; }
}

# =============================================================================
# PHASE 2: cụm k3d + Traefik (có sẵn) + tin Harbor HTTP
# =============================================================================
phase_cluster() {
  log "PHASE cluster: tạo registries.yaml (tin Harbor HTTP)"
  cat > "$REGISTRIES_FILE" <<EOF
mirrors:
  "localhost:30002":
    endpoint:
      - "http://localhost:30002"
configs:
  "localhost:30002":
    tls:
      insecure_skip_verify: true
EOF
  ok "registries.yaml -> $REGISTRIES_FILE"

  if k3d cluster list 2>/dev/null | awk 'NR>1 && $1=="'"$CLUSTER_NAME"'"{f=1} END{exit !f}'; then
    ok "cụm '$CLUSTER_NAME' đã tồn tại (bỏ qua tạo mới)"
    # Luôn ghi lại kubeconfig vào ~/.kube/config với cổng API đúng
    # (tránh lỗi 'connection refused 0.0.0.0:<port>' sau khi tạo lại cụm)
    k3d kubeconfig merge "$CLUSTER_NAME" --kubeconfig-merge-default --kubeconfig-switch-context >/dev/null
    ok "kubeconfig đã trỏ đúng cụm '$CLUSTER_NAME'"
  else
    log "tạo cụm k3d '$CLUSTER_NAME' (1 server + 1 agent)"
    # Traefik ingress: 8080->80, 8443->443 (tránh port 80/443 host đã bị chiếm trên Windows/WSL)
    # 30002 = Harbor; các NodePort còn lại = MLflow/Backend/Frontend/Evidently
    k3d cluster create "$CLUSTER_NAME" \
      --servers 1 --agents 1 --wait \
      --registry-config "$REGISTRIES_FILE" \
      -p "8080:80@loadbalancer" \
      -p "8443:443@loadbalancer" \
      -p "30002:30002@loadbalancer" \
      -p "30050:30050@loadbalancer" \
      -p "30081:30081@loadbalancer" \
      -p "30088:30088@loadbalancer" \
      -p "32388:32388@loadbalancer" \
      -p "32621:32621@loadbalancer"
    # Ghi kubeconfig đúng cổng API vào ~/.kube/config và chuyển context
    k3d kubeconfig merge "$CLUSTER_NAME" --kubeconfig-merge-default --kubeconfig-switch-context >/dev/null
    ok "cụm đã tạo + kubeconfig đã cấu hình"
  fi

  # Kiểm tra kubectl thật sự nói chuyện được với cụm
  if ! kubectl get nodes >/dev/null 2>&1; then
    err "kubectl không kết nối được cụm. Thử: k3d kubeconfig merge $CLUSTER_NAME --kubeconfig-merge-default --kubeconfig-switch-context"
    exit 1
  fi

  log "đợi node Ready..."
  kubectl wait --for=condition=Ready nodes --all --timeout=120s
  log "kiểm tra Traefik (đi kèm k3s)..."
  kubectl -n kube-system rollout status deploy/traefik --timeout=120s || \
    log "Traefik chưa sẵn sàng — k3s thường tự bật, kiểm tra lại sau ở 'kubectl -n kube-system get pods'"

  kubectl get ns "$K8S_NAMESPACE"   >/dev/null 2>&1 || kubectl create ns "$K8S_NAMESPACE"
  kubectl get ns "$ARGOCD_NAMESPACE" >/dev/null 2>&1 || kubectl create ns "$ARGOCD_NAMESPACE"
  kubectl get ns "$HARBOR_NAMESPACE" >/dev/null 2>&1 || kubectl create ns "$HARBOR_NAMESPACE"
  ok "namespaces sẵn sàng"
}

# =============================================================================
# PHASE 3: Harbor (NodePort 30002, HTTP) + project mlops
# =============================================================================
phase_harbor() {
  log "PHASE harbor: cài Harbor qua Helm"
  helm repo list 2>/dev/null | awk 'NR>1 && $1=="harbor"{f=1} END{exit !f}' || \
    helm repo add harbor https://helm.goharbor.io
  helm repo update >/dev/null

  helm upgrade --install harbor harbor/harbor \
    -n "$HARBOR_NAMESPACE" --create-namespace \
    --set expose.type=nodePort \
    --set expose.tls.enabled=false \
    --set expose.nodePort.ports.http.nodePort=30002 \
    --set externalURL="$HARBOR_URL" \
    --set harborAdminPassword="$HARBOR_PASSWORD"

  log "đợi Harbor core/nginx..."
  kubectl -n "$HARBOR_NAMESPACE" rollout status deploy/harbor-core  --timeout=300s
  kubectl -n "$HARBOR_NAMESPACE" rollout status deploy/harbor-nginx --timeout=180s

  log "tạo project 'mlops' nếu chưa có"
  local code
  code="$(curl -s -u "$HARBOR_USERNAME:$HARBOR_PASSWORD" -o /dev/null -w '%{http_code}' "$HARBOR_URL/api/v2.0/projects/mlops" || echo 000)"
  if [[ "$code" == "404" ]]; then
    curl -sS -u "$HARBOR_USERNAME:$HARBOR_PASSWORD" -H 'Content-Type: application/json' \
      -X POST "$HARBOR_URL/api/v2.0/projects" -d '{"project_name":"mlops","public":false}' >/dev/null
    ok "đã tạo project mlops"
  else
    ok "project mlops đã có (hoặc Harbor chưa trả lời: code=$code)"
  fi
}

# =============================================================================
# PHASE 4: ArgoCD + apply Application (GitOps)
# =============================================================================
phase_argocd() {
  log "PHASE argocd: cài ArgoCD qua Helm"
  helm repo list 2>/dev/null | awk 'NR>1 && $1=="argo"{f=1} END{exit !f}' || \
    helm repo add argo https://argoproj.github.io/argo-helm
  helm repo update >/dev/null

  helm upgrade --install argocd argo/argo-cd \
    -n "$ARGOCD_NAMESPACE" --create-namespace

  log "đợi argocd-server..."
  kubectl -n "$ARGOCD_NAMESPACE" rollout status deploy/argocd-server --timeout=300s

  # Lộ ArgoCD UI ra NodePort 30081
  kubectl -n "$ARGOCD_NAMESPACE" patch svc argocd-server --type=json \
    -p='[{"op":"replace","path":"/spec/type","value":"NodePort"},{"op":"add","path":"/spec/ports/0/nodePort","value":30081}]' \
    >/dev/null 2>&1 || true

  log "apply Application (sync k8s/ từ repo)"
  kubectl apply -f "$REPO_ROOT/argocd/application.yaml"
  ok "ArgoCD sẽ tự sync nhánh 'deploy' / path 'k8s'"
}

# =============================================================================
# PHASE 5: harbor-secret cho namespace ứng dụng
# =============================================================================
phase_secret() {
  log "PHASE secret: tạo docker-registry 'harbor-secret'"
  for ns in "$K8S_NAMESPACE"; do
    kubectl get ns "$ns" >/dev/null 2>&1 || kubectl create ns "$ns"
    kubectl -n "$ns" create secret docker-registry harbor-secret \
      --docker-server=localhost:30002 \
      --docker-username="$HARBOR_USERNAME" \
      --docker-password="$HARBOR_PASSWORD" \
      --dry-run=client -o yaml | kubectl apply -f -
    ok "harbor-secret @ $ns"
  done
}

# =============================================================================
# PHASE 6: thông tin truy cập + runner
# =============================================================================
phase_info() {
  log "PHASE info: thông tin truy cập"
  local argo_pw
  argo_pw="$(kubectl -n "$ARGOCD_NAMESPACE" get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' 2>/dev/null | base64 -d 2>/dev/null || echo '(chưa có)')"
  cat <<EOF

  =====================================================================
   ĐÃ DỰNG XONG TẦNG NỀN
  ---------------------------------------------------------------------
   Harbor   : $HARBOR_URL            user=$HARBOR_USERNAME  pass=$HARBOR_PASSWORD
   ArgoCD   : http://localhost:30081       user=admin       pass=$argo_pw
   Traefik  : http://localhost:8080  (Host header: spotify-mlops.local)
   Ingress  : thêm dòng "127.0.0.1 spotify-mlops.local" vào /etc/hosts
              rồi truy cập http://spotify-mlops.local:8080
  ---------------------------------------------------------------------
   Đăng nhập Harbor từ host để push ảnh:
     docker login localhost:30002 -u $HARBOR_USERNAME -p $HARBOR_PASSWORD

   GitHub Actions self-hosted runner:
     bạn đã có script chạy runner -> khởi động nó để CI build & push
     ảnh vào localhost:30002/mlops/... rồi ArgoCD tự deploy.
  ---------------------------------------------------------------------
   Kiểm tra nhanh:
     kubectl get pods -A
     kubectl -n $K8S_NAMESPACE get pods
     kubectl -n $ARGOCD_NAMESPACE get applications
  =====================================================================
EOF
}

# --- entrypoint -----------------------------------------------------------
main() {
  local phase="${1:-all}"
  case "$phase" in
    prereq)  phase_prereq ;;
    cluster) phase_prereq; phase_cluster ;;
    harbor)  phase_harbor ;;
    argocd)  phase_argocd ;;
    secret)  phase_secret ;;
    info)    phase_info ;;
    all)
      phase_prereq
      phase_cluster
      phase_harbor
      phase_secret
      phase_argocd
      phase_info
      ;;
    *) err "phase không hợp lệ: $phase (dùng: prereq|cluster|harbor|argocd|secret|info|all)"; exit 1 ;;
  esac
  ok "PHASE '$phase' hoàn tất"
}
main "$@"
