#!/usr/bin/env bash
# Bootstrap MLflow self-hosted (MySQL + MinIO + MLflow Server) lên cụm k3d sandbox.
#
# Tiền điều kiện:
#   1. Cụm k3d đã có Nginx Ingress + metrics-server (tương tự bước Tuần 7).
#   2. Đã build image mlflow-server:dev và import vào cụm:
#        docker build -t spotify/mlflow-server:dev mlflow-server
#        k3d image import spotify/mlflow-server:dev -c mlops-week7
#
# Chạy:
#   bash k8s/local/mlflow-bootstrap.sh
#
# Sau khi xong sẽ in:
#   - Lệnh port-forward MLflow UI và MinIO Console
#   - Cách add Secret `mlflow-s3-credentials` vào namespace `mlops-sentiment`
set -euo pipefail

CTX="${KCTX:-k3d-mlops-week7}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
KCTL=(kubectl --context "$CTX")

echo "[1/5] Apply namespace + MySQL + MinIO"
"${KCTL[@]}" apply -f "$ROOT/k8s/mlflow/namespace.yaml"
"${KCTL[@]}" apply -f "$ROOT/k8s/mlflow/mysql.yaml"
"${KCTL[@]}" apply -f "$ROOT/k8s/mlflow/minio.yaml"

echo "[2/5] Đợi MySQL + MinIO ready"
"${KCTL[@]}" -n mlflow rollout status statefulset/mysql --timeout=180s
"${KCTL[@]}" -n mlflow rollout status deployment/minio --timeout=120s
"${KCTL[@]}" -n mlflow wait --for=condition=complete job/minio-mc-init --timeout=120s || true

echo "[3/5] Apply MLflow server"
"${KCTL[@]}" apply -f "$ROOT/k8s/mlflow/mlflow.yaml"
"${KCTL[@]}" -n mlflow rollout status deployment/mlflow --timeout=180s

echo "[4/5] Apply Ingress mlflow + minio"
"${KCTL[@]}" apply -f "$ROOT/k8s/mlflow/ingress.yaml" || true

echo "[5/5] Sao chép Secret minio-credentials sang namespace mlops-sentiment"
"${KCTL[@]}" get secret minio-credentials -n mlflow -o yaml \
  | sed -e 's/namespace: mlflow/namespace: mlops-sentiment/' \
        -e 's/name: minio-credentials/name: mlflow-s3-credentials/' \
        -e '/uid:/d' -e '/resourceVersion:/d' -e '/creationTimestamp:/d' \
  | "${KCTL[@]}" apply -f -

cat <<'EOM'

==========================================================
MLflow self-hosted đã sẵn sàng.

  MLflow UI       :  kubectl --context k3d-mlops-week7 -n mlflow port-forward svc/mlflow 5000:5000
                     → http://localhost:5000
  MinIO Console   :  kubectl --context k3d-mlops-week7 -n mlflow port-forward svc/minio 9001:9001
                     → http://localhost:9001  (user: mlflowS3User / pass: minioStrongPwd!2026)
  Qua Ingress     :  thêm vào /etc/hosts:
                       127.0.0.1 mlflow.spotify-mlops.local
                       127.0.0.1 minio.spotify-mlops.local
                     rồi truy cập http://mlflow.spotify-mlops.local:8088/

Test nhanh: log một run dummy để chắc artifact đẩy được lên MinIO:
  kubectl --context k3d-mlops-week7 -n mlflow run mlflow-test --rm -it --restart=Never \
    --image=spotify/mlflow-server:dev --image-pull-policy=IfNotPresent --command -- \
    python -c "
import os, mlflow
os.environ['MLFLOW_S3_ENDPOINT_URL']='http://minio.mlflow.svc:9000'
os.environ['AWS_ACCESS_KEY_ID']='mlflowS3User'
os.environ['AWS_SECRET_ACCESS_KEY']='minioStrongPwd!2026'
mlflow.set_tracking_uri('http://mlflow.mlflow.svc:5000')
mlflow.set_experiment('smoke-test')
with mlflow.start_run() as r:
    mlflow.log_metric('m', 0.42)
    mlflow.log_text('hello world', 'note.txt')
    print('run_id', r.info.run_id, 'artifact_uri', r.info.artifact_uri)
"
==========================================================
EOM
