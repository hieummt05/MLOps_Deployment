"""Ingestion workflows; HTTP handling is in api.routes."""

from services.prediction_fields import prediction_fields
from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

from datetime import datetime
import io
import json
import pandas as pd
from fastapi import HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from db.models import User
from core.config import QUEUE_NAME, TIER_LADDER, TIER_URLS
from services.access import verify_project_access
from repositories import ingestion as repository
from repositories.system_config import find_system_config
from services.routing import (
    TierUnavailable, active_tier, auto_route_predict, call_emotion_tier, predict_review_two_tier,
)
from db.runtime import redis_client


async def analyze_csv(
    file: UploadFile = File(...),
    project_id: int = None,
    dataset_name: str = None,
    apply_mode: str = None,
    model_key: str = None,
    db: Session = None,
    current_user: User = None,
):
    pid_to_save = project_id if project_id else 0
    if pid_to_save != 0:
        verify_project_access(pid_to_save, current_user, db)

    # Only CSV accepts the single-dispatch router. Never store it as a global mode.
    cfg = find_system_config(db)
    if apply_mode is None:
        apply_mode = (cfg.apply_mode if cfg else None) or "manual"
    if apply_mode not in ("manual", "auto", "router"):
        raise HTTPException(status_code=400, detail="Invalid CSV serving mode")
    if model_key is not None and (apply_mode != "manual" or model_key not in TIER_URLS):
        raise HTTPException(status_code=400, detail="Select Basic, Pro or VIP in Manual mode only")
    manual_tier = model_key or active_tier(cfg.current_model_key if cfg else "basic")
    pid_param = str(pid_to_save) if pid_to_save else "default"

    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    summary, results, log_entries = {"positive": 0, "negative": 0, "neutral": 0}, [], []
    tier_distribution = {
        t: 0 for t in TIER_LADDER
    }  # how many rows each tier finally served
    escalations_total = 0

    col = next(
        (c for c in ["text", "review", "comment", "content"] if c in df.columns),
        df.columns[0],
    )

    for i, row in df.head(150).iterrows():
        txt = str(row[col])
        try:
            if apply_mode == "router":
                res = auto_route_predict(txt, pid_param)
            elif apply_mode == "auto":
                res = predict_review_two_tier(txt, pid_param)
            else:
                res = call_emotion_tier(manual_tier, txt, pid_param, timeout=5)
                res = {**res, "status": "ok", "routing": {
                    "attempted_tiers": [manual_tier], "final_tier": manual_tier,
                }}
            route = res["routing"]
            routed_tier = route["final_tier"]
            escalated = len(route["attempted_tiers"]) - 1
            if not isinstance(res.get("sentiment"), str) or res["sentiment"] not in summary:
                raise TierUnavailable("Invalid sentiment")
            sent, conf, m_version = prediction_fields(
                res, missing_confidence=0.0, missing_version=res.get("model_version", "Batch AI")
            )
        except TierUnavailable as exc:
            raise HTTPException(503, detail=f"CSV row {i + 1}: {exc}") from exc

        details = {k: res[k] for k in ("status", "routing", "emotion_labels")}
        summary[sent] += 1
        if routed_tier in tier_distribution:
            tier_distribution[routed_tier] += 1
        escalations_total += escalated
        row_ts = datetime.utcnow()

        entry = {
            "text": txt,
            "sentiment": sent,
            "confidence": conf,
            "project_id": pid_to_save,
            "user": current_user.username,
            "timestamp": row_ts,
            "model_version": m_version,
            "source": "csv_upload",
            **details,
            "apply_mode": apply_mode,
            "routed_tier": routed_tier,
            "escalations": escalated,
            "rating": row.get("rating") or row.get("score") or row.get("stars"),
            "app_version": row.get("version") or row.get("app_version"),
        }

        if dataset_name:
            entry["dataset_name"] = dataset_name

        log_entries.append(entry)
        results.append(
            {
                "id": i,
                **details,
                "text": txt,
                "sentiment": sent,
                "tier": routed_tier,
                "escalations": escalated,
                "time": row_ts.isoformat(),
            }
        )

    # Do not persist a partially predicted batch on model failure.
    if dataset_name:
        for entry in log_entries:
            dataset_repository.insert_one(entry)
    elif log_entries:
        prediction_repository.insert_many(log_entries)
        print(
            f"[DEBUG] Successfully inserted {len(log_entries)} CSV records into MongoDB"
        )

    processed = len(results)
    return {
        "summary": summary,
        "results": results,
        "total": len(df),
        "processed": processed,
        "status": "processed",
        "apply_mode": apply_mode,
        "manual_tier": (manual_tier if apply_mode == "manual" else None),
        "tier_distribution": tier_distribution,
        "escalations_total": escalations_total,
        "escalation_rate": round(escalations_total / processed, 4) if processed else 0,
    }


async def collect_comment(project_uuid: str, data: dict, db: Session = None):
    project = repository.find_project(db, project_uuid)
    if not project:
        print(f"[DEBUG] Webhook failed: Project UUID {project_uuid} not found")
        raise HTTPException(status_code=401, detail="Project not found")

    client_key = data.get("api_key")
    if client_key != project.api_key:
        print(f"[DEBUG] Webhook authentication failed for project_id={project.id}")
        raise HTTPException(status_code=401, detail="Invalid API Key")

    # Robust field extraction
    text_content = data.get("text") or data.get("review_text") or data.get("content")
    if not text_content:
        raise HTTPException(status_code=400, detail="Missing text field")

    payload = {
        "project_id": project.id,
        "text": text_content,
        "user_id": data.get("user_id") or data.get("customer_id") or "anon",
        "timestamp": data.get("timestamp") or datetime.utcnow().isoformat(),
        "rating": data.get("rating") or data.get("score") or data.get("stars"),
        "app_version": data.get("app_version")
        or data.get("version")
        or data.get("release"),
    }

    # Push to Redis for async processing (Prediction -> Save)
    redis_client().lpush(QUEUE_NAME, json.dumps(payload))
    return {"status": "Accepted", "message": "Feedback queued for analysis"}
