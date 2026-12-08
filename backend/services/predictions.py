"""Predictions workflows; HTTP handling is in api.routes."""

from services.prediction_fields import prediction_fields
from repositories import predictions as prediction_repository
from clients.model import predict as model_predict

from datetime import datetime
from sqlalchemy.orm import Session
from db.models import User
from services.access import verify_project_access
from fastapi import HTTPException
from services.routing import (
    resolve_project_routing,
    predict_review_two_tier,
    TierUnavailable,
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
    verify_project_access(project_id, current_user, db)
    apply_mode, manual_url, manual_tier = resolve_project_routing(project_id, db)
    pid_param = str(project_id) if project_id != 0 else "default"

    routed_tier = None
    if apply_mode == "auto":
        try:
            res = predict_review_two_tier(review_text, pid_param)
        except TierUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail="Không có kết quả dự đoán khả dụng.",
            ) from exc

        sent, conf, actual_v = prediction_fields(
            res, missing_confidence=0.0, missing_version=model_version
        )
        routed_tier = res["routing"]["final_tier"]

    else:
        try:
            res = model_predict(manual_url, review_text, pid_param, timeout=10)
            sent, conf, actual_v = prediction_fields(
                res, missing_confidence=1.0, missing_version=model_version
            )
            routed_tier = manual_tier
        except Exception:
            # Giữ hành vi dự phòng cũ của Manual mà test đang bảo vệ.
            res = {"sentiment": "neutral"}
            sent, conf, actual_v = "neutral", 0.0, "Error"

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
            **({key: res[key] for key in ("emotion_labels", "routing", "status")}
               if apply_mode == "auto" else {}),
            "rating": rating,
            "app_version": app_version,
        }
    )
    return res
