"""Connectors workflows; HTTP handling is in api.routes."""

from services.routing import call_emotion_tier

from services.prediction_fields import prediction_fields
from repositories import predictions as prediction_repository
from clients.model import predict as model_predict

import io
import pandas as pd
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from db.models import DataSource, User
from core.config import TIER_URLS
from services.access import verify_project_access
from repositories import connectors as repository
from clients import stores
from workers.crawl import enqueue, rotate, jobs
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from services.routing import get_current_model_url

MODEL_TIER_URLS = TIER_URLS


def get_connectors(project_id: int, db: Session = None, current_user: User = None):
    verify_project_access(project_id, current_user, db)
    return repository.list_data_source_for_project(db, project_id)


def create_connector(
    project_id: int,
    platform: str,
    app_id: str,
    db: Session = None,
    current_user: User = None,
):
    p = verify_project_access(project_id, current_user, db)
    app_id = stores.validate(platform, app_id)
    rotate(db,p)
    p.monitor_strategy = "crawler"
    ds = DataSource(
        project_id=project_id, platform=platform, app_id=app_id, status="active"
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def delete_connector(connector_id: int, db: Session = None, current_user: User = None):
    ds = repository.find_data_source_by_id(connector_id, db)
    if not ds:
        raise HTTPException(status_code=404)
    p=verify_project_access(ds.project_id,current_user,db)
    rotate(db,p)
    db.commit()
    return {"status": "success"}


def sync_connector(connector_id: int, db: Session = None, current_user: User = None):
    ds = repository.find_data_source_by_id(connector_id, db)
    if not ds:
        raise HTTPException(status_code=404)
    p=verify_project_access(ds.project_id,current_user,db)
    return {"job_id":enqueue(ds,p)}


def job_details(job_id,db,user):
    row=jobs.find_one({"_id":job_id},{"lease":0})
    if not row:
        raise HTTPException(404,"Unknown job")
    verify_project_access(row["project_id"],user,db)
    return {**row,"job_id":row.pop("_id")}


def source_info(project_id,db,user):
    p=verify_project_access(project_id,user,db)
    ds=repository.list_data_source_for_project(db,project_id)
    latest=jobs.find_one({"project_id":project_id,"source_epoch":p.source_epoch},
        {"lease":0},sort=[("created_at",-1)])
    done=jobs.find_one({"project_id":project_id,"source_epoch":p.source_epoch,
        "status":{"$in":["Completed","Partial"]}},sort=[("finished_at",-1)])
    return dict(strategy=p.monitor_strategy,epoch=p.source_epoch,
        platform=ds[0].platform if ds else None,app_id=ds[0].app_id if ds and p.monitor_strategy=="crawler" else None,
        last_sync=done["finished_at"].isoformat()+"Z" if done else None,job=latest)


def harvest_data(
    platform: str, app_id: str, limit: int = 100, current_user: User = None
):
    key=stores.validate(platform,app_id)
    try:
        res_reviews=stores.collect(platform,key,limit)
        if not res_reviews:
            raise HTTPException(
                status_code=404,
                detail=f"No data found for App ID: {app_id}. Please check the ID (e.g. com.spotify.music)",
            )

        data = []
        for item in res_reviews:
            sent = (
                "positive"
                if item["score"] >= 4
                else "negative" if item["score"] <= 2 else "neutral"
            )
            data.append(
                {
                    "reviewId": item.get("reviewId"),
                    "text": str(item["content"]),
                    "sentiment": sent,
                    "rating": item["score"],
                    "timestamp": item["at"],
                    "app_version": item.get("reviewCreatedVersion"),
                }
            )
        df = pd.DataFrame(data)
        output = io.BytesIO()
        df.to_csv(output, index=False, encoding="utf-8-sig")
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={
                "X-Review-Count": str(len(data)),
                "Content-Disposition": f"attachment; filename={key}_harvest.csv"
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Harvest failed: {str(e)}")


def compare_tiers(review_text: str, current_user: User = None):
    def benchmark(tier):
        start=monotonic()
        try:
            r=call_emotion_tier(tier,review_text,"default",timeout=5)
            info=r.get("model_info") or {}
            out=dict(emotion=r["emotion"],confidence=r.get("confidence"),status="ok",
                version=r.get("model_version") or info.get("version"),
                inference_time_ms=info.get("inference_time_ms"))
        except Exception:
            out=dict(error="offline",status="failed")
        out["http_ms"]=round((monotonic()-start)*1000,2)
        return out
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(MODEL_TIER_URLS,pool.map(benchmark,MODEL_TIER_URLS)))
