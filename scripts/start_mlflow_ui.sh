#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$ROOT_DIR/.mlops-venv/bin:$PATH"

cd "$ROOT_DIR"
exec "$ROOT_DIR/.mlops-venv/bin/python" -m mlflow server \
  --backend-store-uri sqlite:///mlflow.db \
  --host 127.0.0.1 \
  --port 5000
