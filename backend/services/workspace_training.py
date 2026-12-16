"""Human-reviewed snapshots for the shared 50K training pipeline."""
from collections import Counter
import csv
import hashlib
import io
import json
from itertools import islice
from datetime import datetime, timedelta
import re

from fastapi import HTTPException

from repositories import datasets
from services.training_csv import LABELS, MAX_ROWS, parse_bytes


MIN_REVIEWS = 100


def verified_rows(project_id, name=None):
    for record in datasets.audited_rows(project_id, name):
        if (record.get("verified_by") and record.get("dataset_name")
                and isinstance(record.get("text"), str) and record["text"].strip()
                and record.get("emotion") in LABELS):
            yield record


def require_minimum(count):
    if count < MIN_REVIEWS:
        raise HTTPException(422, f"{count}/{MIN_REVIEWS} eligible reviews. Confirm at least "
                            f"{MIN_REVIEWS - count} more unique reviews in the same batch.")


def remember_preview(result, project_id, tier, user_id, name=None, batch=None):
    # The trainer issues the same opaque token format for CSV and workspace previews.
    # Bind provenance server-side so clients cannot reclassify a failed preview as CSV.
    source = result.get("source", "")
    if not re.fullmatch(r"upload_[0-9a-f]{32}", source):
        raise HTTPException(502, "Invalid preview reference")
    accepted = result.get("accepted")
    if name is not None:
        if type(accepted) is not int or not 0 <= accepted <= len(batch["rows"]):
            raise HTTPException(502, "Invalid trainer count")
        require_minimum(accepted)
        datasets.remember_snapshot(batch["file_sha"], project_id, name)
    expiry = datetime.utcnow() + timedelta(hours=1)
    if result.get("expires"):
        expiry = min(expiry, datetime.utcfromtimestamp(result["expires"]))
    datasets.save_preview({
        "_id": hashlib.sha256(source.encode()).hexdigest(), "project_id": project_id,
        "tier": tier, "user_id": user_id, "batch": name, "accepted": accepted,
        "file_sha": result.get("file_sha"), "expires": expiry,
    })


def check_preview(source, project_id, tier, user_id):
    ticket = datasets.preview({
        "_id": hashlib.sha256(source.encode()).hexdigest(), "project_id": project_id,
        "tier": tier, "user_id": user_id, "expires": {"$gt": datetime.utcnow()},
    })
    if not ticket:
        raise HTTPException(410, "Preview unavailable. Validate your data again.")
    if ticket["batch"] is not None:
        require_minimum(ticket["accepted"])
        if snapshot(project_id, ticket["batch"])["file_sha"] != ticket["file_sha"]:
            raise HTTPException(409, "Reviewed batch changed. Preview this batch again.")


def batches(project_id):
    counts = Counter(row["dataset_name"] for row in verified_rows(project_id))
    return [{"name": name, "count": count} for name, count in sorted(counts.items())]


def snapshot(project_id, name):
    if not name.strip():
        raise HTTPException(422, "Choose an audited dataset.")
    rows = list(islice(verified_rows(project_id, name), MAX_ROWS + 1))
    if not rows:
        raise HTTPException(404, "No verified reviews in this workspace batch.")
    if len(rows) > MAX_ROWS:
        raise HTTPException(422, f"Choose a smaller audit batch (up to {MAX_ROWS} reviews).")
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("text", "emotion"))
    writer.writerows((r["text"], r["emotion"]) for r in rows)
    parsed = parse_bytes(stream.getvalue().encode())
    require_minimum(len(parsed["rows"]))
    # Scope identical content to its provenance without sending the batch name to Airflow.
    identity = ["hitl-v1", project_id, name, parsed["file_sha"]]
    parsed["file_sha"] = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    return parsed


def annotate(uploads):
    by_hash = {}
    for info in uploads:
        if info and info.get("file_sha"):
            by_hash.setdefault(info["file_sha"], []).append(info)
    if by_hash:
        for record in datasets.snapshots(by_hash):
            for info in by_hash[record["_id"]]:
                info.update(workspace_id=record["project_id"], batch=record["batch"])
