"""Embedded queue consumer. Lifecycle owns its thread and stop event."""

from services.prediction_fields import prediction_fields
from repositories import predictions as prediction_repository
from clients.model import predict as model_predict

import json
from db.runtime import SessionLocal, redis_client
from db.models import Ticket
from core.config import QUEUE_NAME
from services.routing import resolve_project_routing, auto_route_predict
from services.notifications import check_and_trigger_alerts
from core.timestamps import review_timestamp


def process_review(data, db_session):
    """Predict, persist, create a negative ticket and evaluate alerts for one item."""
    pid, txt = data["project_id"], data["text"]
    msg_ts = review_timestamp(data.get("timestamp"))
    # Per-workspace routing: manual fixed tier or auto (router + cascade)
    apply_mode, manual_url, manual_tier = resolve_project_routing(pid, db_session)
    pid_param = str(pid) if pid != 0 else "default"
    print(f"📡 [WORKER] mode={apply_mode} tier={manual_tier} (Project: {pid})")

    try:
        if apply_mode == "auto":
            res = auto_route_predict(txt, pid_param)
        else:
            res = model_predict(manual_url, txt, pid_param, timeout=10)
        sent, conf, m_version = prediction_fields(
            res, missing_confidence=1.0, missing_version="Unknown"
        )
    except:
        sent, conf, m_version = "neutral", 0.0, "Error"

    prediction_repository.insert_one(
        {
            "text": txt,
            "sentiment": sent,
            "confidence": conf,
            "project_id": pid,
            "user": data.get("user_id", "worker"),
            "timestamp": msg_ts,
            "source": "webhook_async",
            "model_version": m_version,
            "rating": data.get("rating"),
            "app_version": data.get("app_version"),
        }
    )

    if sent == "negative":
        db_session.add(
            Ticket(project_id=pid, review_text=txt, sentiment_score="negative")
        )
        db_session.commit()

    # Check Thresholds for this project
    check_and_trigger_alerts(pid, db_session)


def redis_worker(stop_event):
    """Consume the existing Redis queue until application shutdown is requested."""
    queue = redis_client()
    while not stop_event.is_set():
        try:
            message = queue.brpop(QUEUE_NAME, timeout=5)
            if message:
                data = json.loads(message[1])
                with SessionLocal() as db_session:
                    process_review(data, db_session)
        except Exception as error:
            print(f"[WORKER ERROR] {error}")
            stop_event.wait(2)
