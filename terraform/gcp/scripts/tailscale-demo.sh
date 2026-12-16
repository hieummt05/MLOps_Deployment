#!/usr/bin/env bash
# Run in Ubuntu WSL, with the temporary KUBECONFIG from cluster.sh connect.
set -euo pipefail
: "${KUBECONFIG:?Run bash scripts/cluster.sh connect in another terminal and export the temporary KUBECONFIG}"
[[ -s "$KUBECONFIG" ]] || { echo "Temporary KUBECONFIG missing. Reconnect to K3s." >&2; exit 1; }
nodes=$(kubectl --request-timeout=10s get nodes -o name | sort)
if [[ "$nodes" != $'node/mlops-k3s-demo-agent\nnode/mlops-k3s-demo-server' ]]; then
    echo "Wrong cluster; expected GCP demo." >&2
    exit 1
fi
ts() { kubectl -n demo-access exec deploy/mlops-demo -c tailscale -- tailscale "$@"; }
state() {
    ts status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["BackendState"])'
}
mode=${1:-status}
case "$mode" in
    login)
        ts up --hostname=mlops-demo --accept-dns=false --accept-routes=false --timeout=10m
        ;;
    status|enable) ;;
    stop)
        ts down
        exit
        ;;
    *) echo "Use login | enable | status | stop" >&2; exit 2 ;;
esac
if [[ "$(state)" != Running ]]; then
    echo "Device offline. Run: bash scripts/tailscale-demo.sh login" >&2
    exit 1
fi
if [[ "$mode" == login ]]; then
    echo "Connected. Check MagicDNS and HTTPS Certificates at https://login.tailscale.com/admin/dns"
    echo "To publish privately: bash scripts/tailscale-demo.sh enable"
    exit 0
fi
if [[ "$mode" == enable ]]; then
    # Keep traffic private: Serve, not Funnel. TLS on the two internal
    # loopback upstreams uses the original demo services' self-signed certs.
    for i in 0 1 2 3 4 5 6; do
        protocol=http
        if (( i == 3 || i == 4 )); then protocol=https+insecure; fi
        ts serve --bg --https="$((31000+i))" "$protocol://127.0.0.1:$((11000+i))"
    done
fi
dns=$(ts status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')
ts serve status --json | python3 -c '
import json, sys
config = json.load(sys.stdin) or {}
host = sys.argv[1]
if not host or any((config.get("AllowFunnel") or {}).values()):
    sys.exit("Check MagicDNS and private Serve settings before sharing.")
for port, name, path in [(31000,"Frontend","/"),(31001,"Backend","/openapi.json"),(31002,"MLflow","/"),(31003,"Argo CD","/"),(31004,"Harbor","/"),(31005,"Evidently","/"),(31006,"Airflow","/")]:
    addr = f"{host}:{port}"
    if not (config.get("TCP") or {}).get(str(port),{}).get("HTTPS") or addr not in (config.get("Web") or {}):
        sys.exit("Not all seven services are configured. Run: bash scripts/tailscale-demo.sh enable")
    print(f"{name:10} https://{addr}{path}")
' "$dns"
