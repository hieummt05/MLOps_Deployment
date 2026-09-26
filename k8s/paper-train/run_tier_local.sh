#!/usr/bin/env bash
set -euo pipefail

TIER="${1:-}"
case "${TIER}" in
  pro|premium) ;;
  *)
    echo "usage: $0 <pro|premium>" >&2
    exit 2
    ;;
esac

DIR="$(cd "$(dirname "$0")" && pwd)"
export KUBECONFIG="${KUBECONFIG:-/home/administrator/HK2_2025-2026/emotionops-kubeconfig.yaml}"
JOB="paper-train-local-${TIER}"
LOGDIR="${DIR}/logs"
LOGFILE="${LOGDIR}/train_local_${TIER}.log"
mkdir -p "${LOGDIR}"

kubectl delete job "${JOB}" -n mlops-sentiment --ignore-not-found
sed "s/__TIER__/${TIER}/g" "${DIR}/train-job.local.template.yaml" | kubectl apply -f -
echo "Job ${JOB} created. Waiting for the trainer pod..."
kubectl wait --for=condition=ready pod -l "job-name=${JOB}" \
  -n mlops-sentiment --timeout=600s

set +e
kubectl logs -f "job/${JOB}" -n mlops-sentiment 2>&1 | tee "${LOGFILE}"
LOG_STATUS=${PIPESTATUS[0]}
set -e

kubectl wait --for=condition=complete "job/${JOB}" \
  -n mlops-sentiment --timeout=60s || true
kubectl get job "${JOB}" -n mlops-sentiment
echo "Log saved to ${LOGFILE}"

SUCCEEDED="$(kubectl get job "${JOB}" -n mlops-sentiment \
  -o jsonpath='{.status.succeeded}')"
if [[ "${LOG_STATUS}" -ne 0 || "${SUCCEEDED:-0}" != "1" ]]; then
  echo "Training job ${JOB} did not complete successfully." >&2
  exit 1
fi
