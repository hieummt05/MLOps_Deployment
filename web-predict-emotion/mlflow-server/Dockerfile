FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir \
        --default-timeout=300 \
        --retries 10 \
        --index-url https://pypi.tuna.tsinghua.edu.cn/simple/ \
        --extra-index-url https://pypi.org/simple/ \
        --trusted-host pypi.tuna.tsinghua.edu.cn \
        -r requirements.txt

EXPOSE 5000

# Backend store + artifact root nhận từ env (xem k8s/mlflow/mlflow.yaml).
#   BACKEND_STORE_URI: ví dụ "mysql+pymysql://mlflow:<pwd>@mysql:3306/mlflow"
#   DEFAULT_ARTIFACT_ROOT: ví dụ "s3://mlflow-artifacts/"
#   MLFLOW_S3_ENDPOINT_URL: ví dụ "http://minio:9000" (chỉ với MinIO)
CMD mlflow server \
    --host 0.0.0.0 --port 5000 \
    --backend-store-uri "${BACKEND_STORE_URI}" \
    --default-artifact-root "${DEFAULT_ARTIFACT_ROOT}" \
    --serve-artifacts
