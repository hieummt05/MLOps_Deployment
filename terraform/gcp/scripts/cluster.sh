#!/usr/bin/env bash
# Run in WSL. No global kubectl context is changed.
set +x
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
case ${1:-} in
  join|check|connect|argocd) ;;
  *) echo "Usage: bash scripts/cluster.sh {join|check|connect|argocd}" >&2; exit 2 ;;
esac

config=$(terraform -chdir="$root/environments/demo" output -json cluster)
read -r project zone server agent < <(python3 -c '
import sys, json
cfg = json.load(sys.stdin)
print(cfg["project"], cfg["zone"], cfg["server"], cfg["agent"])
' <<<"$config")
echo "Target: $project / $zone / $server + $agent" >&2
ssh_node() {
  local node=$1 command=$2
  shift 2
  gcloud compute ssh "$node" --project="$project" --zone="$zone" \
    --tunnel-through-iap --ssh-flag=-T --command="$command" "$@"
}

check() {
  ssh_node "$server" "sudo k3s kubectl wait --for=condition=Ready --timeout=180s node/$server node/$agent &&
    sudo k3s kubectl get nodes -o wide &&
    sudo k3s kubectl -n kube-system rollout status deployment/metrics-server --timeout=180s &&
    timeout 120 bash -c 'until sudo k3s kubectl top node $server && sudo k3s kubectl top node $agent; do sleep 5; done'"
}

case "$1" in
  join)
    for node in "$server" "$agent"; do
      ssh_node "$node" 'timeout 600 bash -c "until test -f /var/lib/mlops-k3s-installed; do sleep 5; done"' || {
        echo "Check IAP/OS Login and sudo journalctl -u google-startup-scripts.service on $node." >&2
        exit 1
      }
    done
    # Do not stream a partial token or gcloud diagnostics into the worker.
    token=$(ssh_node "$server" 'sudo test ! -L /var/lib/rancher/k3s/server/agent-token && sudo cat /var/lib/rancher/k3s/server/agent-token')
    [[ "$token" =~ ^K10[[:xdigit:]]{64}::node:[[:xdigit:]]{64}$ ]] || {
      echo "Missing or unexpected agent token. Refusing to join." >&2
      exit 1
    }
    receive=$(cat <<'REMOTE'
    sudo bash -eu -c '
      umask 077
      dest=/etc/rancher/k3s/join-token
      read -r secret
      [[ "$secret" =~ ^K10[[:xdigit:]]{64}::node:[[:xdigit:]]{64}$ ]] || exit 1
      printf "%s\n" "$secret" > "$dest.new"
      mv "$dest.new" "$dest"
      systemctl enable --now k3s-agent
    '
REMOTE
)
    printf '%s\n' "$token" | ssh_node "$agent" "$receive"
    unset token
    ssh_node "$server" "timeout 180 bash -c 'until sudo k3s kubectl get node $agent; do sleep 5; done'"
    check
    ;;
  check) check ;;
  connect)
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    ssh_node "$server" 'sudo cat /etc/rancher/k3s/k3s.yaml' |
      sed 's|https://127.0.0.1:6443|https://127.0.0.1:16443|' > "$temp/config"
    grep -q 'server: https://127.0.0.1:16443' "$temp/config"
    ssh_node "$server" "echo 'Tunnel active. In another WSL terminal: export KUBECONFIG=$temp/config'; exec cat >/dev/null" \
      --ssh-flag=-oExitOnForwardFailure=yes --ssh-flag=-L127.0.0.1:16443:127.0.0.1:6443
    ;;
  argocd)
    # Install only Argo CD. Never auto-sync the local Docker Desktop manifests.
    temp=$(mktemp -d)
    trap 'rm -rf "$temp"' EXIT
    cd "$temp"
    curl -fsSL --retry 3 https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.6/manifests/install.yaml -o install.yaml
    echo '5c6cc5d6f5ceb096106c593680ef0b99c49e70a0186bc8cd6f8c8ea868025d5e  install.yaml' | sha256sum -c -
    ssh_node "$server" 'sudo k3s kubectl create namespace argocd --dry-run=client -o yaml | sudo k3s kubectl apply -f -'
    ssh_node "$server" 'sudo k3s kubectl apply -n argocd --server-side -f - &&
      sudo k3s kubectl rollout status deployment/argocd-server -n argocd --timeout=300s' < install.yaml
    ;;
esac
