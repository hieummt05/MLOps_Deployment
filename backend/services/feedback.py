"""Feedback workflows; HTTP handling is in api.routes."""

from services.prediction_fields import EMOTIONS, legacy_polarity, emotion_of

from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

from datetime import datetime
from fastapi import HTTPException
from bson import ObjectId
from sqlalchemy.orm import Session
from db.models import HitlComment, User
from services.log_scope import monitor_scope
from services.access import verify_project_access, log_audit
from repositories import feedback as repository


def _target(project, key, source_epoch):
    project_id = project.id if project else None
    if not project_id or not ObjectId.is_valid(key):
        raise HTTPException(404, "Review not found")
    scope = {"project_id": {"$in": [project_id, str(project_id)]}}
    if source_epoch is not None:
        if project.source_epoch != source_epoch:
            raise HTTPException(409, "Source changed; reload Monitoring before submitting")
        scope = monitor_scope(project)
    return {"_id": ObjectId(key), **scope}


def correction(
    prediction_id: str,
    corrected_sentiment: str,
    project_id: int,
    db: Session = None,
    db_hitl: Session = None,
    current_user: User = None,
    source_epoch=None,
):
    project = verify_project_access(project_id, current_user, db)

    # 1. Update MongoDB
    res = prediction_repository.find_one_and_update(
        _target(project, prediction_id, source_epoch),
        {"$set": ({"emotion_corrected": corrected_sentiment, "sentiment_corrected": legacy_polarity(corrected_sentiment)}
                   if corrected_sentiment in EMOTIONS else {"sentiment_corrected": corrected_sentiment})},
        return_document=True,
    )

    if not res:
        raise HTTPException(404, "Review not found")

    # 2. Update MySQL HITL table if record exists (match by text and project)
    if res:
        txt = res.get("text")
        hitl_rec = repository.find_hitl_comment_for_project(db_hitl, project_id, txt)
        if hitl_rec:
            hitl_rec.sentiment_label = corrected_sentiment
            hitl_rec.auditor_username = current_user.username
            hitl_rec.audit_notes = f"Corrected via UI Audit by {current_user.username}"
            db_hitl.commit()
        else:
            # If not in MySQL yet, add it as an audited record
            new_audit = HitlComment(
                project_id=project_id,
                text=txt,
                sentiment_label=corrected_sentiment,
                auditor_username=current_user.username,
                audit_notes="Pushed to Audit from UI",
                timestamp=res.get("timestamp") or datetime.utcnow(),
            )
            db_hitl.add(new_audit)
            db_hitl.commit()

    return {"status": "success", "synced_to_mysql": True}


def get_hitl_audit(
    project_id: int = None, access_db=None, db: Session = None, current_user: User = None
):
    verify_project_access(project_id or 0, current_user, access_db)
    query = repository.query_hitl_comment(db)
    if project_id:
        query = query.filter(HitlComment.project_id == project_id)
    return query.order_by(HitlComment.timestamp.desc()).limit(100).all()


def add_hitl_audit(
    project_id: int,
    text: str,
    sentiment: str,
    notes: str = "",
    timestamp: str = None,
    access_db=None,
    db: Session = None,
    current_user: User = None,
):
    verify_project_access(project_id, current_user, access_db)
    comment_ts = datetime.utcnow()
    if timestamp:
        try:
            comment_ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except:
            pass
    comment = HitlComment(
        project_id=project_id,
        text=text,
        sentiment_label=sentiment,
        auditor_username=current_user.username,
        audit_notes=notes,
        timestamp=comment_ts,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def submit_audit_batch(
    dataset_name: str,
    project_id: int,
    prediction_ids: list[str],
    db: Session = None,
    current_user: User = None,
    source_epoch=None,
):
    project = verify_project_access(project_id, current_user, db)


    records = []
    for key in dict.fromkeys(prediction_ids):
        record = prediction_repository.find_one(_target(project, key, source_epoch))
        if not record:
            raise HTTPException(404, "Review not found")
        records.append(record)
    count = 0
    for record in records:
        # 2. Prepare for training_datasets (Use corrected sentiment if exists)
        final_sentiment = record.get("sentiment_corrected") or record.get(
            "sentiment", "neutral"
        )

        entry = {
            "text": record.get("text"),
            "sentiment": final_sentiment,
            "emotion": record.get("emotion_corrected") or emotion_of(record),
            "confidence": 1.0,  # Human verified
            "project_id": project_id,
            "dataset_name": dataset_name,
            "timestamp": datetime.utcnow(),
            "source": "hitl_audit",
            "rating": record.get("rating"),
            "app_version": record.get("app_version"),
        }

        # 3. Insert into global training collection (Upsert by text and dataset name)
        dataset_repository.update_one(
            {"project_id": project_id, "text": entry["text"], "dataset_name": dataset_name},
            {"$set": entry},
            upsert=True,
        )

        # 4. Mark original as audited
        prediction_repository.update_one(
            _target(project, record["_id"], source_epoch), {"$set": {"is_audited": True}}
        )
        count += 1

    log_audit(
        db,
        current_user,
        "SUBMIT_HITL_BATCH",
        f"Submitted {count} records to dataset {dataset_name}",
        project_id,
    )
    return {"status": "success", "count": count}
