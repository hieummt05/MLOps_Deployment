"""Predictions workflows; HTTP handling is in api.routes."""

from services.prediction_fields import prediction_fields
from repositories import predictions as prediction_repository

from datetime import datetime
from sqlalchemy.orm import Session
from db.models import User
from services.access import verify_project_access
from fastapi import HTTPException
from services.routing import (
    resolve_project_routing,
    predict_review_two_tier,
    TierUnavailable, call_emotion_tier,
)

async def predict(
    review_text: str,
    project_id: int,
    model_version: str = "Production",
    rating: int = None,
    app_version: str = None,
    db: Session = None,
    current_user: User = None,
):
    """Authorize one comment, resolve routing, call the model, and save history.

    Return the model response unchanged. Workspace settings override globals;
    routing and channel-specific fallback values remain in dedicated modules.
    """
    if model_version != "Production":
        raise HTTPException(422, "Instant Analysis serves Production only.")
    verify_project_access(project_id, current_user, db)
    apply_mode, manual_url, manual_tier = resolve_project_routing(project_id, db)
    pid_param = str(project_id) if project_id != 0 else "default"

    try:
        if apply_mode == "auto":
            res = predict_review_two_tier(review_text, pid_param)
            routed_tier = res["routing"]["final_tier"]
        else:
            res = call_emotion_tier(manual_tier, review_text, pid_param, timeout=10)
            routed_tier = manual_tier
    except TierUnavailable as exc:
        raise HTTPException(status_code=503, detail="No valid emotion prediction available.") from exc

    actual_v = res.get("model_version") or (res.get("model_info") or {}).get("version")
    res = {"status": "ok", "tier": routed_tier, **res, "model_version": actual_v}
    sent, conf, _ = prediction_fields(res, missing_confidence=0.0)
    prediction_repository.insert_one(
        {
            "text": review_text,
            "sentiment": sent,
            "confidence": conf,
            "project_id": project_id,
            "user": current_user.username,
            "timestamp": datetime.utcnow(),
            "model_version": actual_v,
            "source": "instant_analysis",
            "apply_mode": apply_mode,
            "routed_tier": routed_tier,
            **{k: res[k] for k in ("emotion", "emotion_labels", "routing", "status") if k in res},
            "rating": rating,
            "app_version": app_version,
        }
    )
    return res
