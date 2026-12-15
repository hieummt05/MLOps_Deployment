"""Runtime configuration; importing this module performs no network I/O."""

import os

DATABASE_URL = os.getenv("DATABASE_URL", "")
MYSQL_URL = os.getenv("MYSQL_URL", "")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongodb:27017")
MODEL_API_URL = os.getenv("MODEL_API_URL", "http://model-service:8000")
MLFLOW_URL = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.ntdevopsmlflow.io.vn")
AIRFLOW_URL = os.getenv("AIRFLOW_URL", "http://airflow-api-server.airflow:8080")
AIRFLOW_AUTH = os.getenv("AIRFLOW_AUTH", "")
SECRET_KEY = os.getenv("JWT_SECRET", "")
BOOTSTRAP_ADMIN_USERNAME = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "admin")
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
DEMO_ADMIN_INVITE = os.getenv("DEMO_ADMIN_INVITE", "").strip()
ALGORITHM = "HS256"


def get_jwt_secret():
    """Fail closed instead of signing tokens with a shared development secret."""
    if len(SECRET_KEY.strip()) < 32:
        raise RuntimeError("JWT_SECRET must be configured with at least 32 characters")
    return SECRET_KEY


def validate_runtime_config():
    """Check required settings at startup without logging credential values."""
    missing = [
        name
        for name, value in (("DATABASE_URL", DATABASE_URL), ("MYSQL_URL", MYSQL_URL))
        if not value.strip()
    ]
    if len(SECRET_KEY.strip()) < 32:
        missing.append("JWT_SECRET (at least 32 characters)")
    if missing:
        raise RuntimeError("Missing or invalid runtime configuration: " + ", ".join(missing))

# The dedicated bulk router is a selector, never an emotion tier.
TIER_URLS = {
    "basic": MODEL_API_URL,
    "pro": "http://model-pro-service:8000",
    "vip": "http://model-vip-service:8000",
}
TIER_LADDER = tuple(TIER_URLS)
ROUTER_URL = os.getenv("ROUTER_URL", "http://model-router-service:8000")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT_VAL", 6379))
QUEUE_NAME = "sentiment_webhook_queue"
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
