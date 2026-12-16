"""Ingestion workflows; HTTP handling is in api.routes."""

from services.prediction_fields import EMOTIONS, prediction_fields
from repositories import datasets as dataset_repository
from repositories import predictions as prediction_repository

from datetime import datetime
import io
import json
import csv
from fastapi import HTTPException, UploadFile, File
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from db.models import User
from core.config import QUEUE_NAME, TIER_LADDER, TIER_URLS
from services.access import verify_project_access
from repositories import ingestion as repository
from repositories.system_config import find_system_config
from services.routing import (
    TierUnavailable, active_tier, auto_route_predict, batch_tier, call_emotion_tier,
)
from db.runtime import redis_client


REVIEW_COLUMNS = ("text", "review", "comment", "content", "review_text", "raw_text")


def _csv_lines(decoded):
    """csv.reader(strict=True) alone allows stray quotes inside unquoted fields."""
    in_quotes = False
    for number, line in enumerate(io.StringIO(decoded, newline=""), 1):
        i = 0
        while i < len(line):
            quote = line.find('"', i)
            if quote < 0:
                break
            if in_quotes and line.startswith('""', quote):
                i = quote + 2
                continue
            if not in_quotes and quote and line[quote - 1] != ",":
                raise HTTPException(422, f"Row {number}: Unexpected quote in unquoted field.")
            in_quotes = not in_quotes
            i = quote + 1
        yield line


def validate_csv(content):
    """Validate the entire file before inference; retain only the first 150 records."""
    rows, errors, total = [], [], 0
    try:
        decoded = content.decode("utf-8-sig")
        reader = csv.reader(_csv_lines(decoded), strict=True)
        names = [c.strip().lower() for c in next(reader, [])]
        if not names or len(set(names)) != len(names) or "" in names:
            raise HTTPException(422, "Expected a non-empty CSV with unique column names.")
        column = next((c for c in REVIEW_COLUMNS if c in names), None)
        if not column:
            raise HTTPException(422, "Expected a review column: " + ", ".join(REVIEW_COLUMNS))
        line = reader.line_num + 1
        for fields in reader:
            total += 1
            if len(fields) != len(names):
                errors.append(f"Row {line}: Expected {len(names)} fields.")
            elif not fields[names.index(column)].strip():
                errors.append(f"Row {line}: Review is empty.")
            elif len(fields[names.index(column)]) > 12000:
                errors.append(f"Row {line}: Review exceeds 12000 characters.")
            elif total <= 150:
                rows.append(dict(zip(names, fields)))
            line = reader.line_num + 1
    except UnicodeDecodeError as exc:
        raise HTTPException(422, "Save the CSV using UTF-8 encoding.") from exc
    except csv.Error as exc:
        raise HTTPException(422, f"Row {reader.line_num}: Invalid CSV format.") from exc
    if not total:
        raise HTTPException(422, "CSV has no reviews.")
    if errors:
        raise HTTPException(422, "CSV validation failed:\n" + "\n".join(errors) + "\nNo predictions were saved.")
    return rows, column, total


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

    # A CSV never inherits the Basic -> VIP policy from Instant Analysis.
    if apply_mode is None:
        apply_mode = "router"
    if apply_mode not in ("manual", "router"):
        raise HTTPException(status_code=400, detail="CSV supports manual or router only")
    if model_key is not None and (apply_mode != "manual" or model_key not in TIER_URLS):
        raise HTTPException(status_code=400, detail="Select Basic, Pro or VIP in Manual mode only")
    manual_tier = model_key
    if apply_mode == "manual" and manual_tier is None:
        cfg = find_system_config(db)
        manual_tier = active_tier(cfg.current_model_key if cfg else "basic")
    pid_param = str(pid_to_save) if pid_to_save else "default"

    content = await file.read()
    rows, col, total = validate_csv(content)
    summary, results, log_entries = dict.fromkeys(EMOTIONS, 0), [], []
    tier_distribution = {
        t: 0 for t in TIER_LADDER
    }  # how many rows each tier finally served
    escalations_total = 0

    for i, row in enumerate(rows):
        txt = row[col]
        try:
            if apply_mode == "router":
                res = await run_in_threadpool(auto_route_predict, txt, pid_param)
            else:
                res = await run_in_threadpool(
                    batch_tier, call_emotion_tier, manual_tier, txt, pid_param, timeout=5
                )
                res = {**res, "status": "ok", "routing": {
                    "attempted_tiers": [manual_tier], "final_tier": manual_tier,
                }}
            route = res["routing"]
            routed_tier = route["final_tier"]
            escalated = len(route["attempted_tiers"]) - 1
            sent, conf, m_version = prediction_fields(
                res, missing_confidence=0.0, missing_version=res.get("model_version", "Batch AI")
            )
        except TierUnavailable as exc:
            raise HTTPException(503, detail=f"CSV row {i + 1}: {exc}") from exc

        details = {k: res[k] for k in ("status", "routing", "emotion_labels", "emotion")}
        summary[res["emotion"]] += 1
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
                "model_version": m_version,
                "confidence": conf,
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
        "total": total,
        "skipped": total - processed,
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

    if project.monitor_strategy == "crawler":
        raise HTTPException(409, "Webhook not active")
    payload = {
        "source_epoch": project.source_epoch,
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
