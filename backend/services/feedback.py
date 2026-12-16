"""Feedback workflows; HTTP handling is in api.routes."""

from services.prediction_fields import EMOTIONS, legacy_polarity

from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

from datetime import datetime
from hashlib import sha256
from fastapi import HTTPException
from bson import ObjectId
from sqlalchemy.orm import Session
from db.models import HitlComment, User
from services.training_csv import MAX_ROWS, review_key
from services.workspace_training import batches, verified_rows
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
    review_sha=None,
):
    project = verify_project_access(project_id, current_user, db)

    target = _target(project, prediction_id, source_epoch)
    original = prediction_repository.find_one(target)
    if not original:
        raise HTTPException(404, "Review not found")
    text = original.get("text") or ""
    digest = sha256(text.encode()).hexdigest()
    if review_sha and review_sha != digest:
        raise HTTPException(409, "Review changed. Reload Monitoring and confirm it again.")
    target["text"] = text
    unchanged = (original.get("corrected_sha") == digest and
                 original.get("emotion_corrected") == corrected_sentiment)
    # Match the exact text so a concurrent sync cannot inherit approval.
    res = prediction_repository.find_one_and_update(
        target,
        {"$set": ({"emotion_corrected": corrected_sentiment,
                    "corrected_by": current_user.id, "corrected_sha": digest,
                    "is_audited": unchanged and bool(original.get("is_audited")),
                    "sentiment_corrected": legacy_polarity(corrected_sentiment)}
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


def audit_datasets(project_id, current_user, db):
    if not verify_project_access(project_id, current_user, db):
        raise HTTPException(422, "Select a workspace.")
    return batches(project_id)


def submit_audit_batch(
    dataset_name: str,
    project_id: int,
    prediction_ids: list[str],
    db: Session = None,
    current_user: User = None,
    source_epoch=None,
    mode=None,
):
    project = verify_project_access(project_id, current_user, db)
    if not project or mode not in (None, "create", "append"):
        raise HTTPException(422, "Choose a workspace and a valid save mode.")

    if not prediction_ids:
        raise HTTPException(422, "Confirm at least one review.")
    dataset_name = dataset_name.strip()
    if not dataset_name or len(dataset_name) > 100:
        raise HTTPException(422, "Use a batch name of 1–100 characters.")
    # Serialize saves per workspace, including the existence and capacity checks.
    db.refresh(project, with_for_update=True)
    scope = {"project_id": project_id, "dataset_name": dataset_name, "source": "hitl_audit"}
    existing = dataset_repository.count_documents(scope)
    if mode == "create" and existing:
        raise HTTPException(409, "Dataset already exists. Choose Add to existing or another name.")
    known = {review_key(r["text"]): r["emotion"] for r in verified_rows(project_id, dataset_name)}
    if mode == "append" and not known:
        raise HTTPException(404, "Dataset not found in this workspace. Reopen the list.")
    records = []
    skipped = 0
    for key in dict.fromkeys(prediction_ids):
        record = prediction_repository.find_one(_target(project, key, source_epoch))
        if not record:
            raise HTTPException(404, "Review not found")
        if record.get("emotion_corrected") not in EMOTIONS or record.get("corrected_by") != current_user.id:
            raise HTTPException(422, "Confirm or correct every emotion before committing.")
        text = record.get("text") or ""
        if record.get("corrected_sha") != sha256(text.encode()).hexdigest():
            raise HTTPException(409, "Review changed. Confirm it again.")
        if not text.strip() or len(text.strip()) > 512 or "\x00" in text:
            raise HTTPException(422, "Use reviews with 1–512 characters without NUL.")
        # Old clients without a mode keep their original exact-text upsert semantics.
        if mode:
            normalized = review_key(text)
            if normalized in known:
                if known[normalized] != record["emotion_corrected"]:
                    raise HTTPException(409, "Conflicting labels for the same review. Check the labels or use a different dataset.")
                skipped += 1
                continue
            known[normalized] = record["emotion_corrected"]
        records.append(record)
    texts = list({r["text"] for r in records})
    if len(texts) + dataset_repository.count_documents({**scope, "text": {"$nin": texts}}) > MAX_ROWS:
        raise HTTPException(422, "This batch would exceed 250 reviews. Choose a new batch name.")
    count = 0
    for record in records:
        # 2. Prepare for training_datasets (Use corrected sentiment if exists)
        final_sentiment = record.get("sentiment_corrected") or record.get(
            "sentiment", "neutral"
        )

        entry = {
            "text": record.get("text"),
            "sentiment": final_sentiment,
            "emotion": record["emotion_corrected"],
            "verified_by": current_user.id,
            "prediction_id": str(record["_id"]),
            "project_id": project_id,
            "dataset_name": dataset_name,
            "timestamp": datetime.utcnow(),
            "source": "hitl_audit",
            "rating": record.get("rating"),
            "app_version": record.get("app_version"),
        }

        # Keep reviewed rows distinct from unreviewed CSV predictions.
        dataset_repository.update_one(
            {"project_id": project_id, "text": entry["text"], "dataset_name": dataset_name,
             "source": "hitl_audit"},
            {"$set": entry},
            upsert=True,
        )

        # 4. Mark original as audited
        prediction_repository.update_one(
            {**_target(project, record["_id"], source_epoch), "text": record["text"],
             "emotion_corrected": record["emotion_corrected"], "corrected_by": current_user.id},
            {"$set": {"is_audited": True, "audit_batch": dataset_name}}
        )
        count += 1

    log_audit(
        db,
        current_user,
        "SUBMIT_HITL_BATCH",
        f"Submitted {count} records to dataset {dataset_name}",
        project_id,
    )
    total = sum(1 for _ in verified_rows(project_id, dataset_name))
    return {"status": "success", "count": count, "skipped": skipped, "total": total}
