"""Analytics workflows; HTTP handling is in api.routes."""

from services.log_scope import log_query, LOG_ORDER
from services.prediction_fields import EMOTIONS, emotion_of

from repositories import predictions as prediction_repository

from datetime import datetime
from hashlib import sha256
from fastapi import HTTPException
from sqlalchemy.orm import Session
from db.models import User
from repositories import analytics as repository


def get_audit_logs(db: Session = None, current_user: User = None):
    if current_user.role != "admin":
        raise HTTPException(status_code=403)
    return repository.recent_audit_logs(db)


def get_stats(project_id: int = None, db: Session = None, current_user: User = None):
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
                try:
                    results[k]["ratings"].append(float(rating))
                except (TypeError, ValueError):
                    pass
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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")
    query.update({"sentiment": "negative"})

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")
    query.update({"sentiment": "positive"})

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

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
    query = log_query(project_id, db, current_user, "monitoring" if project_id else "history")

    cursor = prediction_repository.find(query).sort("timestamp", -1)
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


def get_history(project_id=None, db=None, current_user=None, page=None, page_size=None,
                emotion=None, source=None, sentiment=None, scope="history"):
    query = log_query(project_id, db, current_user, scope, emotion, source, sentiment)
    paged = page is not None or page_size is not None
    page = 1 if page is None else page
    page_size = 50 if page_size is None else page_size
    if page < 1 or page_size not in (25, 50, 100):
        raise HTTPException(422, "Invalid page or page_size")
    cursor = prediction_repository.find(query).sort(LOG_ORDER)
    if paged:
        total = prediction_repository.count_documents(query)
        cursor = cursor.skip((page - 1) * page_size).limit(page_size)
    else:
        cursor = cursor.limit(200)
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
                "review_sha": sha256((d.get("text") or "").encode()).hexdigest() if scope == "monitoring" else None,
                "audit_batch": d.get("audit_batch") if d.get("is_audited") else None,
                "routed_tier": d.get("routed_tier"),
                "sentiment": d.get("sentiment", "neutral"),
                "sentiment_corrected": d.get("sentiment_corrected"),
                "confidence": d.get("confidence"),
                "timestamp": ts_str,
                "model_version": d.get("model_version"),
            }
        )
    if paged:
        return dict(items=history, page=page, page_size=page_size, total=total,
                    total_pages=(total + page_size - 1) // page_size)
    return history
