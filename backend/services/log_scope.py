"""Shared Mongo filters: scope and authorization precede all user filters."""
from fastapi import HTTPException
from services.access import verify_project_access
from services.prediction_fields import EMOTIONS

LOG_ORDER = [("timestamp", -1), ("_id", -1)]


def monitor_scope(project):
    source = {"crawler": "crawler", "webhook": "webhook_async"}.get(project.monitor_strategy)
    return {"project_id": {"$in": [project.id, str(project.id)]},
            "source_epoch": project.source_epoch, "source": source or {"$in": []}}


def log_query(project_id, db, current_user, scope="history", emotion=None,
              source=None, sentiment=None):
    if scope not in ("history", "monitoring") or (scope == "monitoring" and not project_id):
        raise HTTPException(422, "Invalid log scope")
    if project_id:
        project = verify_project_access(project_id, current_user, db)
        query = monitor_scope(project) if scope == "monitoring" else {
            "project_id": {"$in": [project_id, str(project_id)]}}
    else:
        query = {"project_id": {"$in": [0, "0", None]},
                 "source": {"$in": ["instant_analysis", "Bulk Analysis", "csv_upload"]}}
        if current_user.role not in ("admin", "ai_engineer", "analyst"):
            query["user"] = current_user.username

    conditions = [query]
    if source and source != "all":
        conditions.append({"source": source})
    if sentiment in EMOTIONS:  # legacy CSV selector
        emotion, sentiment = emotion or sentiment, None
    if emotion and emotion != "all":
        if emotion not in EMOTIONS:
            raise HTTPException(422, "Unknown emotion")
        conditions.append({"$or": [
            {"emotion_corrected": emotion},
            {"emotion_corrected": None, "emotion": emotion, "emotion_labels": {"$exists": False}},
            {"emotion_corrected": None, "emotion_labels": [emotion],
             "$or": [{"emotion": emotion}, {"emotion": {"$exists": False}}]},
        ]})
    if sentiment and sentiment != "all":
        conditions.append({"$or": [{"sentiment_corrected": sentiment},
                                   {"sentiment_corrected": None, "sentiment": sentiment}]})
    return {"$and": conditions}
