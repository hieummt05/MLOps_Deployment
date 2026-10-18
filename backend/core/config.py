"""Runtime configuration; importing this module performs no network I/O."""

import os
import json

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

# ====== TIERED SERVING / AUTO APPLY (difficulty router + confidence cascade) ======
TIER_URLS = {
    "basic": "http://model-service:8000",
    "standard": "http://model-standard-service:8000",
    "pro": "http://model-pro-service:8000",
    "premium": "http://model-premium-service:8000",
    "vip": "http://model-vip-service:8000",
}
TIER_LADDER = ["basic", "standard", "pro", "premium", "vip"]
# Learned difficulty router (Pha 2): separate service that predicts the start tier.
# Falls back to the length/negation heuristic when unreachable or disabled.
ROUTER_URL = os.getenv("ROUTER_URL", "http://model-router-service:8000")
USE_LEARNED_ROUTER = os.getenv("USE_LEARNED_ROUTER", "true").lower() == "true"
# Auto Apply: escalate to a stronger tier when a tier's confidence (max
# predict_proba) is below tau. Unified tau = 0.80, calibrated on a labelled
# 2400-sample set (knee of the cost<->accuracy curve; FrugalGPT-style range
# 0.5-0.8). VIP is the top of the ladder, so it never escalates.
AUTO_CONF_THRESHOLD = {
    "basic": float(os.getenv("AUTO_TH_BASIC", "0.80")),
    "standard": float(os.getenv("AUTO_TH_STANDARD", "0.80")),
    "pro": float(os.getenv("AUTO_TH_PRO", "0.80")),
    "premium": float(os.getenv("AUTO_TH_PREMIUM", "0.80")),
    "vip": 0.0,
}
# Escalation map: on low confidence a tier jumps to a stronger tier
# (skip-level, overridable via AUTO_ESCALATION_JSON). July 2026 equal-sample
# calibration: Standard is the strongest classic tier, and inserting
# Pro/Premium in the path lowers end-to-end accuracy (they answer confidently
# on comments VIP would get right). Path: basic -> standard -> vip.
AUTO_ESCALATION_NEXT = json.loads(
    os.getenv(
        "AUTO_ESCALATION_JSON",
        json.dumps(
            {
                "basic": "standard",
                "standard": "vip",
                "pro": "vip",
                "premium": "vip",
                "vip": None,
            }
        ),
    )
)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT_VAL", 6379))
QUEUE_NAME = "sentiment_webhook_queue"
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
