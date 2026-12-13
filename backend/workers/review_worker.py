"""Embedded queue consumer. Lifecycle owns its thread and stop event."""

from services.prediction_fields import prediction_fields
from repositories import predictions as prediction_repository

import json
from db.runtime import SessionLocal, redis_client
from db.models import Ticket
from core.config import QUEUE_NAME
from services.routing import resolve_project_routing, predict_review_two_tier, call_emotion_tier
from services.notifications import check_and_trigger_alerts
from core.timestamps import review_timestamp


def process_review(data, db_session):
    """Predict, persist, create a negative ticket and evaluate alerts for one item."""
    pid, txt = data["project_id"], data["text"]
    msg_ts = review_timestamp(data.get("timestamp"))
    # Per-workspace routing: manual fixed tier or the shared Basic/VIP controller.
    apply_mode, manual_url, manual_tier = resolve_project_routing(pid, db_session)
    pid_param = str(pid) if pid != 0 else "default"
    print(f"📡 [WORKER] mode={apply_mode} tier={manual_tier} (Project: {pid})")

    serving_fields = {}
    if apply_mode == "auto":
        # TierUnavailable propagates to the consumer's error handler; there is
        # no prediction to save and no reason to create a ticket or alert.
        res = predict_review_two_tier(txt, pid_param)
        sent, conf, m_version = prediction_fields(
            res, missing_confidence=0.0, missing_version="Unknown"
        )
        serving_fields = {
            "apply_mode": apply_mode,
            "routed_tier": res["routing"]["final_tier"],
            "routing": res["routing"],
            "status": res["status"],
            "emotion_labels": res["emotion_labels"],
        }
    else:
        res = call_emotion_tier(manual_tier, txt, pid_param, timeout=10)
        sent, conf, m_version = prediction_fields(res, missing_confidence=0.0, missing_version="Unknown")
        serving_fields = {"apply_mode": "manual", "routed_tier": manual_tier}
    serving_fields.update(emotion=res["emotion"], emotion_labels=res["emotion_labels"])

    prediction_repository.insert_one(
        {
            "text": txt,
            "sentiment": sent,
            "confidence": conf,
            "project_id": pid,
            "user": data.get("user_id", "worker"),
            "timestamp": msg_ts,
            "source": "webhook_async",
            **serving_fields,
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
