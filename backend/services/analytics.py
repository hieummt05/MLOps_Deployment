"""Analytics workflows; HTTP handling is in api.routes."""

from services.prediction_fields import EMOTIONS, emotion_of

from repositories import predictions as prediction_repository

from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import User
from services.access import verify_project_access
from repositories import analytics as repository


def get_audit_logs(db: Session = None, current_user: User = None):
    if current_user.role != "admin":
        raise HTTPException(status_code=403)
    return repository.recent_audit_logs(db)


def monitor_scope(project):
    query={"project_id":{"$in":[project.id,str(project.id)]}}
    if project.monitor_strategy or project.source_epoch!="initial":
        query["source_epoch"]=project.source_epoch
        query["source"]={"crawler":"crawler","webhook":"webhook_async"}.get(project.monitor_strategy,"unconfigured")
    return query


def get_stats(project_id: int = None, db: Session = None, current_user: User = None):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))
    elif current_user.role not in ["admin", "ai_engineer", "analyst"]:
        query["project_id"] = {
            "$in": [
                p.id for p in repository.list_project_ids_by_owner(current_user, db)
            ]
        }

    cursor = prediction_repository.find(query)
    counts = {"positive": 0, "negative": 0, "neutral": 0, "total": 0}
    for d in cursor:
        sent = d.get("sentiment_corrected") or d.get("sentiment", "neutral")
        if sent in counts:
            counts[sent] += 1
        counts["total"] += 1

    # Prediction counts alone cannot measure accuracy or distribution drift.
    return {"total_predictions": counts["total"], "accuracy": None, "drift_score": None}


def get_monthly_analytics(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))
    elif current_user.role not in ["admin", "ai_engineer", "analyst"]:
        query["project_id"] = {
            "$in": [
                p.id for p in repository.list_project_ids_by_owner(current_user, db)
            ]
        }

    cursor = prediction_repository.find(query)
    results = {}
    for d in cursor:
        ts = d.get("timestamp")
        if not ts:
            continue
        if isinstance(ts, str):
            try:
                if " " in ts and "T" not in ts:
                    ts = ts.replace(" ", "T")
                if ts.endswith("Z"):
                    ts = ts.replace("Z", "+00:00")
                ts = datetime.fromisoformat(ts)
            except:
                continue

        try:
            k = ts.strftime("%Y-%m")
            sent = d.get("sentiment_corrected") or d.get("sentiment", "neutral")
            rating = d.get("rating")
            if k not in results:
                results[k] = {
                    "positive": 0,
                    "negative": 0,
                    "neutral": 0,
                    "ratings": [],
                    "emotions": dict.fromkeys(EMOTIONS, 0),
                    "count": 0,
                }
            emotion = d.get("emotion_corrected") or emotion_of(d)
            if emotion in EMOTIONS:
                results[k]["emotions"][emotion] += 1
            if sent in ("positive", "negative", "neutral"):
                results[k][sent] += 1
            if rating is not None:
                results[k]["ratings"].append(float(rating))
            results[k]["count"] += 1
        except:
            continue

    final = []
    for d, c in results.items():
        avg_r = sum(c["ratings"]) / len(c["ratings"]) if c["ratings"] else 0
        final.append(
            {
                "date": d,
                **c["emotions"],
                "positive": c["positive"],
                "negative": c["negative"],
                "neutral": c["neutral"],
                "avg_rating": round(avg_r, 2),
                "count": c["count"],
            }
        )
    return sorted(final, key=lambda x: x["date"])


def get_top_issues(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {"sentiment": "negative"}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query).sort("timestamp", -1).limit(1000)
    words = {}
    stop_words = {
        "the",
        "a",
        "to",
        "and",
        "is",
        "in",
        "it",
        "of",
        "for",
        "with",
        "this",
        "my",
        "on",
        "app",
        "spotify",
        "music",
    }
    for d in cursor:
        txt = d.get("text", "").lower()
        for w in txt.split():
            w = "".join(filter(str.isalnum, w))
            if len(w) > 3 and w not in stop_words:
                words[w] = words.get(w, 0) + 1

    top = sorted(
        [{"word": w, "count": c} for w, c in words.items()],
        key=lambda x: x["count"],
        reverse=True,
    )[:10]
    return top


def get_top_positive_issues(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {"sentiment": "positive"}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query).sort("timestamp", -1).limit(1000)
    words = {}
    stop_words = {
        "the",
        "a",
        "to",
        "and",
        "is",
        "in",
        "it",
        "of",
        "for",
        "with",
        "this",
        "my",
        "on",
        "app",
        "spotify",
        "music",
        "great",
        "good",
        "nice",
        "love",
        "best",
        "like",
    }
    for d in cursor:
        txt = d.get("text", "").lower()
        for w in txt.split():
            w = "".join(filter(str.isalnum, w))
            if len(w) > 3 and w not in stop_words:
                words[w] = words.get(w, 0) + 1

    top = sorted(
        [{"word": w, "count": c} for w, c in words.items()],
        key=lambda x: x["count"],
        reverse=True,
    )[:10]
    return top


def get_version_negative_sentiment(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query)
    versions = {}
    for d in cursor:
        v = d.get("app_version") or "Unknown"
        if v not in versions:
            versions[v] = {"negative": 0, "total": 0}
        sent = d.get("sentiment_corrected") or d.get("sentiment", "neutral")
        if sent == "negative":
            versions[v]["negative"] += 1
        versions[v]["total"] += 1

    res = []
    for v, stats in versions.items():
        if stats["total"] > 5:
            res.append(
                {
                    "version": v,
                    "negative_rate": round(stats["negative"] / stats["total"] * 100, 1),
                    "total": stats["total"],
                }
            )
    return sorted(res, key=lambda x: x["version"], reverse=True)[:10]


def get_version_sentiment(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query)
    versions = {}
    for d in cursor:
        v = d.get("app_version") or "Unknown"
        if v not in versions:
            versions[v] = {"positive": 0, "total": 0, "emotions": dict.fromkeys(EMOTIONS, 0)}
        emotion = d.get("emotion_corrected") or emotion_of(d)
        if emotion in EMOTIONS:
            versions[v]["emotions"][emotion] += 1
        sent = d.get("sentiment_corrected") or d.get("sentiment", "neutral")
        if sent == "positive":
            versions[v]["positive"] += 1
        versions[v]["total"] += 1

    res = []
    for v, stats in versions.items():
        if stats["total"] > 5:
            res.append(
                {
                    "version": v,
                    **{k: round(n * 100 / max(1, sum(stats["emotions"].values())), 1)
                       for k, n in stats["emotions"].items()},
                    "positive_rate": round(stats["positive"] / stats["total"] * 100, 1),
                    "total": stats["total"],
                }
            )
    return sorted(res, key=lambda x: x["version"], reverse=True)[:10]


def get_heatmap(project_id: int = None, db: Session = None, current_user: User = None):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query)
    heatmap = {}  # (day, hour) -> count
    for d in cursor:
        ts = d.get("timestamp")
        if not ts:
            continue
        if isinstance(ts, str):
            try:
                ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except:
                continue

        try:
            day = ts.weekday()  # 0-6
            hour = ts.hour  # 0-23
            key = f"{day}-{hour}"
            heatmap[key] = heatmap.get(key, 0) + 1
        except:
            continue

    return [
        {"day": int(k.split("-")[0]), "hour": int(k.split("-")[1]), "value": v}
        for k, v in heatmap.items()
    ]


def get_rating_distribution(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))

    cursor = prediction_repository.find(query)
    dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    for d in cursor:
        r = d.get("rating")
        if r and int(r) in dist:
            dist[int(r)] += 1
    return [{"rating": r, "count": c} for r, c in dist.items()]


def get_daily_analytics(
    project_id: int = None, db: Session = None, current_user: User = None
):
    query = {}
    if project_id:
        query.update(monitor_scope(verify_project_access(project_id,current_user,db)))
    elif current_user.role not in ["admin", "ai_engineer", "analyst"]:
        query["project_id"] = {
            "$in": [
                p.id for p in repository.list_project_ids_by_owner(current_user, db)
            ]
        }

    cursor = prediction_repository.find(query).sort("timestamp", -1).limit(5000)
    results = {}
    for d in cursor:
        ts = d.get("timestamp")
        if not ts:
            continue
        if isinstance(ts, str):
            try:
                if " " in ts and "T" not in ts:
                    ts = ts.replace(" ", "T")
                if ts.endswith("Z"):
                    ts = ts.replace("Z", "+00:00")
                ts = datetime.fromisoformat(ts)
            except:
                continue

        try:
            k = ts.strftime("%Y-%m-%d")
            sent = d.get("sentiment_corrected") or d.get("sentiment", "neutral")
            if k not in results:
                results[k] = {"positive": 0, "negative": 0, "neutral": 0}
            if sent in results[k]:
                results[k][sent] += 1
        except:
            continue

    return sorted(
        [{"date": d, **c} for d, c in results.items()], key=lambda x: x["date"]
    )


def get_history(project_id: int = None, db: Session = None, current_user: User = None):
    query = {}
    pid_val = 0 if project_id is None or project_id == 0 else project_id
    print(f"[DEBUG] get_history for pid={pid_val}, user={current_user.username}")

    if pid_val != 0:
        verify_project_access(pid_val, current_user, db)
        query["project_id"] = {"$in": [pid_val, str(pid_val)]}
    else:
        # Global HUB View: Focus on manual/ad-hoc analysis
        ad_hoc_sources = ["instant_analysis", "Bulk Analysis", "csv_upload"]
        if current_user.role not in ["admin", "ai_engineer", "analyst"]:
            # Regular users see their OWN projects + all Global ad-hoc (id 0/None)
            my_pids = [
                r[0] for r in repository.list_project_ids_by_owner(current_user, db)
            ]
            query["$or"] = [
                {"project_id": {"$in": my_pids + [str(pid) for pid in my_pids]}},
                {"project_id": {"$in": [0, "0", None]}},
                {"source": {"$in": ad_hoc_sources}},
            ]
        else:
            # Admins see ad-hoc sources first at HUB
            query["source"] = {"$in": ad_hoc_sources + ["webhook_async", "crawler"]}

    cursor = prediction_repository.find(query).sort("timestamp", -1).limit(200)
    history = []
    for d in cursor:
        ts = d.get("timestamp")
        ts_str = ts.isoformat() if ts and hasattr(ts, "isoformat") else str(ts or "")
        history.append(
            {
                "id": str(d["_id"]),
                "source": d.get("source"), "source_epoch": d.get("source_epoch","legacy"),
                "text": d.get("text", "No Content"),
                "emotion": emotion_of(d),
                "emotion_corrected": d.get("emotion_corrected"),
                "routed_tier": d.get("routed_tier"),
                "sentiment": d.get("sentiment", "neutral"),
                "sentiment_corrected": d.get("sentiment_corrected"),
                "confidence": d.get("confidence", 1.0),
                "timestamp": ts_str,
                "model_version": d.get("model_version", "Production"),
            }
        )
    print(f"[DEBUG] Found {len(history)} records for this HUB query")
    return history
