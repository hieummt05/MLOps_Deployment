"""Durable Mongo job ledger, Redis wakeups and a bounded store worker."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from clients import stores, http
from services import routing
from services.prediction_fields import emotion_of
from requests.exceptions import RequestException
from db.models import Project, DataSource
from db.runtime import CollectionHandle, SessionLocal, preds_log_col, redis_client
from services.routing import resolve_project_routing, call_emotion_tier, predict_review_two_tier, TierUnavailable
from services.prediction_fields import prediction_fields

jobs = CollectionHandle("sync_jobs")
QUEUE = "sync:reviews:v2"


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def rotate(db, project):
    project.source_epoch = uuid4().hex
    jobs.update_many({"project_id": project.id, "active": True},
        {"$set":{"status":"Cancelled","finished_at":now()},"$unset":{"active":""}})
    db.query(DataSource).filter_by(project_id=project.id).delete()


def enqueue(ds, project):
    if ds.platform not in (stores.PLAY, stores.APPLE) or project.monitor_strategy!="crawler":
        raise HTTPException(409,"Select an active store first")
    job=dict(_id=uuid4().hex, project_id=project.id, connector_id=ds.id,
        source_epoch=project.source_epoch, platform=ds.platform,app_id=ds.app_id,
        active=True,status="Pending",created_at=now(),processed=0,total=0,saved=0,errors=0,inserted=0,updated=0,skipped=0)
    keys = [("project_id", 1), ("connector_id", 1)]
    index = jobs.index_information().get("one_active_sync", {})
    if (index.get("key") != keys or not index.get("unique")
            or index.get("partialFilterExpression") != {"active": True}):
        jobs.create_index(keys, unique=True, partialFilterExpression={"active": True},
                          name="one_active_sync")
    try:
        jobs.insert_one(job)
    except DuplicateKeyError:
        other=jobs.find_one({"connector_id":ds.id,"project_id":project.id,"active":True})
        if not other:
            raise HTTPException(409,"Sync just finished. Refresh.")
        return other["_id"]
    try:
        redis_client().lpush(QUEUE, job["_id"])
    except Exception:
        # The recovery loop also scans pending jobs.
        pass
    return job["_id"]


def serving_config(mode, tier):
    """Snapshot serving metadata once per sync. Unknown versions disable reuse."""
    tiers = ("basic", "vip") if mode == "auto" else (tier,)
    versions = {}
    for key in tiers:
        try:
            r = http.get(routing.TIER_URLS[key] + "/metadata", timeout=3)
            r.raise_for_status()
            meta = r.json()
            if meta.get("tier") != key or not meta.get("model_version"):
                return None
            versions[key] = [meta["model_version"], meta.get("weights_sha256")]
        except (RequestException, ValueError, AttributeError):
            return None
    result = {"mode": mode, "versions": versions}
    if mode == "auto":
        result["threshold"] = routing.threshold_for({"model_version": versions["basic"][0]})
    return result


def reusable(old, source, config):
    if not old or not config or old.get("serving_config") != config:
        return False
    version = config["versions"].get(old.get("routed_tier"))
    return (old.get("status") == "ok" and emotion_of(old) is not None
            and version is not None and version[0] == old.get("model_version")
            and all(old.get(k) == v for k, v in source.items()))


def execute(jid, stop=None):
    claim={"_id":jid,"active":True,"status":"Pending"}
    token=uuid4().hex
    job=jobs.find_one_and_update(claim,{"$set":{"status":"Running","lease":token,"heartbeat":now()}})
    if not job:
        return
    lock={"_id":jid,"active":True,"lease":token}
    def finish(status,**extra):
        jobs.update_one(lock,{"$set":dict(status=status,finished_at=now(),**extra),"$unset":{"active":""}})
    errors = 0
    def current(db):
        return db.query(Project).filter_by(id=job["project_id"],monitor_strategy="crawler",
            source_epoch=job["source_epoch"]).with_for_update().first()
    try:
        with SessionLocal() as db:
            if not current(db):
                return finish("Cancelled")
            mode,_,tier=resolve_project_routing(job["project_id"],db)
        rows=stores.collect(job["platform"],job["app_id"])
        jobs.update_one(lock,{"$set":{"total":len(rows),"heartbeat":now()}})
        config = serving_config(mode, tier)
        inserted = updated = skipped = errors = 0
        pid=str(job["project_id"])
        for i,item in enumerate(rows):
            if stop and stop.is_set():
                jobs.update_one(lock,{"$set":{"status":"Pending"}})
                return
            if not jobs.find_one(lock):
                return
            try:
                txt = item["content"]
                key = {k:job[k] for k in ("project_id","source_epoch","platform","app_id")}
                key["store_review_id"] = str(item["reviewId"])
                ts = item["at"]
                if ts.tzinfo:
                    ts = ts.astimezone(timezone.utc).replace(tzinfo=None)
                source = dict(text=txt, timestamp=ts.replace(microsecond=ts.microsecond//1000*1000),
                              rating=item.get("score"), app_version=item.get("reviewCreatedVersion"))
                old = preds_log_col.find_one(key)
                if reusable(old, source, config):
                    skipped += 1
                else:
                    out = (predict_review_two_tier(txt,pid) if mode=="auto"
                           else routing.batch_tier(call_emotion_tier, tier, txt, pid))
                    sentiment,confidence,version = prediction_fields(out,missing_version="Unknown")
                    fields = dict(**source, source="crawler", emotion=out["emotion"],
                        emotion_labels=out["emotion_labels"],sentiment=sentiment,
                        confidence=confidence,model_version=out.get("model_version",version),
                        apply_mode=mode,routing=out.get("routing"),serving_config=config,
                        routed_tier=out.get("routing",{}).get("final_tier",tier),status=out.get("status","ok"))
                    with SessionLocal() as db:
                        if not current(db) or not jobs.find_one(lock):
                            return finish("Cancelled")
                        # Never overwrite auditor fields. Timing alone is not a data change.
                        if old and all(old.get(k)==v for k,v in fields.items() if k!="routing"):
                            skipped += 1
                        else:
                            fields["collected_at"] = now()
                            write = preds_log_col.update_one(key,{"$set":fields},upsert=True)
                            if write.upserted_id is not None:
                                inserted += 1
                            else:
                                updated += 1
            except (TierUnavailable,KeyError,ValueError,TypeError):
                errors += 1
            jobs.update_one(lock,{"$set":dict(processed=i+1,saved=inserted+updated,
                inserted=inserted,updated=updated,skipped=skipped,errors=errors,heartbeat=now())})
        finish(("Partial" if inserted+updated+skipped else "Failed") if errors else "Completed",
               message=f"{errors} reviews could not be classified" if errors else "")
    except Exception as exc:
        finish("Failed",errors=errors + 1,message=exc.detail if isinstance(exc,HTTPException) else "Sync interrupted: "+type(exc).__name__)

def run(stop):
    next_scan=datetime.min
    while not stop.is_set():
        try:
            queue=redis_client()
            if now()>=next_scan:
                next_scan=now()+timedelta(seconds=30)
                jobs.update_many({"active":True,"status":"Running","heartbeat":{"$lt":now()-timedelta(minutes=10)}},
                                 {"$set":{"status":"Pending"},"$unset":{"lease":""}})
                for doc in jobs.find({"status":"Pending","active":True},{"_id":1}):
                    queue.lpush(QUEUE,doc["_id"])
                with SessionLocal() as db:
                    for ds,project in db.query(DataSource,Project).join(Project,DataSource.project_id==Project.id).filter(
                        DataSource.status=="active",DataSource.schedule=="daily",
                        DataSource.platform.in_([stores.PLAY,stores.APPLE]),Project.monitor_strategy=="crawler"):
                        if not jobs.find_one({"connector_id":ds.id,"source_epoch":project.source_epoch,
                                              "created_at":{"$gt":now()-timedelta(days=1)}}):
                            enqueue(ds,project)
            item=queue.brpop(QUEUE,timeout=2)
            if item:
                execute(item[1].decode(),stop)
        except Exception as exc:
            print("Crawler loop:",type(exc).__name__,flush=True)
            stop.wait(3)
