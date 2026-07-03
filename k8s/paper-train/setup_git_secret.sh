#!/usr/bin/env bash
# Create/refresh the git-token secret on the AWS cluster from the local gh CLI
# login, and verify the token actually clones the repo.
set -euo pipefail
export KUBECONFIG=/home/administrator/.kube/nt114-aws.yaml

TOKEN="$(gh auth token)"
echo "token length: ${#TOKEN}"

rm -rf /tmp/clonetest_gh
if GIT_TERMINAL_PROMPT=0 git -c credential.helper= clone --depth 1 \
    "https://oauth2:${TOKEN}@github.com/Hiunehihi/MLOps_Deployment.git" \
    /tmp/clonetest_gh 2>&1 | tail -1; then
  echo "CLONE WITH TOKEN: OK"
else
  echo "CLONE WITH TOKEN: FAILED"
  exit 1
fi

kubectl delete secret git-token -n mlops-sentiment --ignore-not-found
kubectl create secret generic git-token -n mlops-sentiment \
  --from-literal=GITHUB_TOKEN="$TOKEN"
echo "secret refreshed"
