#!/usr/bin/env bash
# No Terraform credentials, cloud calls, real tokens or writes to either node.
set -euo pipefail
cd "$(dirname "$0")"
terraform() {
  [[ "$*" == *"output -json cluster" ]] || return 20
  echo '{"project":"demo-mlops-123","zone":"asia-southeast1-a","server":"test-server","agent":"test-agent"}'
}
gcloud() {
  [[ "$*" == *"--project=demo-mlops-123"* && "$*" == *"--tunnel-through-iap"* ]] || return 21
  local arg command=""
  for arg in "$@"; do
    if [[ "$arg" == --command=* ]]; then command=${arg#--command=}; fi
  done
  bash -n -c "$command" || return 22
  case "$command" in
    *"sudo cat /var/lib/rancher/k3s/server/agent-token"*)
      [[ "$3" == test-server ]] || return 23
      printf '%s\n' "$sample"
      ;;
    *"systemctl enable --now k3s-agent"*)
      [[ "$3" == test-agent && "$*" != *"$sample"* ]] || return 24
      local incoming
      read -r incoming
      [[ "$incoming" == "$sample" ]] || return 25
      echo "joined"
      ;;
    *"top node test-agent"*) echo "metrics" ;;
    *"mlops-k3s-installed"*|*"get node test-agent"*) ;;
    *) return 26 ;;
  esac
}
export -f terraform gcloud
printf -v sample 'K10%064d::node:%064d' 1 2
export sample
result=$(bash cluster.sh join 2>&1)
[[ "$result" == *joined* && "$result" == *metrics* && "$result" != *"$sample"* ]]
echo "PASS: agent receives token only via stdin; metrics checked"
sample=${sample/::node:/::server:}
if result=$(bash cluster.sh join 2>&1); then exit 1; fi
[[ "$result" == *"Refusing to join"* && "$result" != *joined* && "$result" != *"$sample"* ]]
echo "PASS: rejects admin credentials"
