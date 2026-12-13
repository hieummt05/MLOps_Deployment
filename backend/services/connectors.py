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
from clients.google_play import reviews, Sort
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
    p.monitor_strategy = "crawler"
    repository.delete_data_source_for_project(db, project_id)
    ds = DataSource(
        project_id=project_id, platform=platform, app_id=app_id, status="active"
    )
    db.add(ds)
    db.commit()
    return ds


def delete_connector(connector_id: int, db: Session = None, current_user: User = None):
    ds = repository.find_data_source_by_id(connector_id, db)
    if not ds:
        raise HTTPException(status_code=404)
    verify_project_access(ds.project_id, current_user, db)
    db.delete(ds)
    db.commit()
    return {"status": "success"}


def sync_connector(connector_id: int, db: Session = None, current_user: User = None):
    ds = repository.find_data_source_by_id(connector_id, db)
    if not ds:
        raise HTTPException(status_code=404)
    verify_project_access(ds.project_id, current_user, db)

    if ds.platform == "Google Play":
        print(f"[DEBUG] Syncing Google Play for {ds.app_id} (Project {ds.project_id})")
        try:
            # Fetch Newest and Most Relevant to get better distribution
            res_new, _ = reviews(
                ds.app_id, lang="en", country="us", sort=Sort.NEWEST, count=250
            )
            res_rel, _ = reviews(
                ds.app_id, lang="en", country="us", sort=Sort.MOST_RELEVANT, count=250
            )

            seen_ids = set()
            count = 0
            for item in res_new + res_rel:
                r_id = item.get("reviewId")
                if not r_id or r_id in seen_ids:
                    continue
                seen_ids.add(r_id)

                txt = str(item["content"])
                item_ts = item["at"]

                pred_res = {}
                # Dynamic Routing: Use the globally selected model
                try:
                    target_url = get_current_model_url(db)
                    pred_res = model_predict(
                        target_url,
                        txt,
                        str(ds.project_id),
                        timeout=5,
                    )
                    sent, conf, m_ver = prediction_fields(
                        pred_res, missing_confidence=1.0, missing_version="Production"
                    )
                except:
                    sent, conf, m_ver = "neutral", 0.0, "Error"

                entry = {
                    "reviewId": r_id,
                    "emotion": pred_res.get("emotion"),
                    "text": txt,
                    "sentiment": sent,
                    "confidence": conf,
                    "project_id": ds.project_id,
                    "timestamp": item_ts,
                    "source": "crawler",
                    "model_version": m_ver,
                    "rating": item.get("score"),
                    "app_version": item.get("reviewCreatedVersion"),
                }

                # UPSERT logic: Update if exists, else insert
                prediction_repository.update_one(
                    {"reviewId": r_id}, {"$set": entry}, upsert=True
                )
                count += 1

            print(f"[DEBUG] Upserted {count} records into MongoDB")
            return {"synced_count": count}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Crawl failed: {str(e)}")

    return {"synced_count": 0}


def harvest_data(
    platform: str, app_id: str, limit: int = 100, current_user: User = None
):
    if platform != "Google Play":
        raise HTTPException(
            status_code=400, detail="Only Google Play supported for harvest"
        )
    try:
        # Use provided limit for flexibility
        res_reviews, _ = reviews(
            app_id, lang="en", country="us", sort=Sort.NEWEST, count=limit
        )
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
                "Content-Disposition": f"attachment; filename={app_id}_harvest.csv"
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Harvest failed: {str(e)}")


def compare_tiers(review_text: str, current_user: User = None):
    results = {}
    for tier, url in MODEL_TIER_URLS.items():
        try:
            res = call_emotion_tier(tier, review_text, "default", timeout=5)
            results[tier] = {
                "emotion": res["emotion"],
                "confidence": res.get("confidence", 0.0),
                "version": res.get("model_info", {}).get("version", "N/A"),
            }
        except:
            results[tier] = {
                "error": "offline",
                "confidence": 0.0,
                "version": "offline",
            }
    return results
