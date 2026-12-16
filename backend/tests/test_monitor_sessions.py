from datetime import datetime
from unittest.mock import Mock
from fastapi import HTTPException
from clients import stores
from workers import crawl
from services.routing import TierUnavailable
from core.security import create_access_token
import pytest

def test_store_ids_and_pages(monkeypatch):
    assert stores.normalize(stores.PLAY,"https://play.google.com/store/apps/details?id=com.spotify.music&hl=en")=="com.spotify.music"
    assert stores.normalize(stores.APPLE,"https://apps.apple.com/us/app/spotify/id324684580")=="324684580"
    with pytest.raises(HTTPException):
        stores.normalize(stores.APPLE,"https://invalid.example/id324684580")
    entry={k:{"label":v} for k,v in {"id":"1","im:rating":"4","content":"ok","updated":"2026-01-01T20:00:00Z"}.items()}
    monkeypatch.setattr(stores,"apple",Mock(return_value={"feed":{"entry":[entry,entry]}}))
    assert len(stores.collect(stores.APPLE,"324684580"))==1

def test_rename_and_source_isolation(client,resources,auth,monkeypatch):
    other={"Authorization":"Bearer "+create_access_token({"sub":"alice","role":"user"})}
    url="/api/projects/1"
    before=client.get(url,headers=auth).json()
    assert client.patch(url,params={"name":"New"},headers=other).status_code==403
    assert client.patch(url,params={"name":"Two"},headers=auth).status_code==409
    assert client.patch(url,params={"name":"New"},headers=auth).status_code==200
    assert client.get(url,headers=auth).json()["api_key"]==before["api_key"]
    monkeypatch.setattr(stores,"validate",lambda _,k:k)
    monkeypatch.setattr(stores,"collect",Mock(return_value=[{"content":"foo","reviewId":"same","at":datetime.now()}]))
    out=dict(emotion="joy",emotion_labels=["joy"],routing={"final_tier":"basic"})
    monkeypatch.setattr(crawl,"call_emotion_tier",Mock(return_value=out))
    auto=Mock(return_value=out)
    monkeypatch.setattr(crawl,"predict_review_two_tier",auto)
    def start(pid):
        ds=client.post("/api/connectors",params=dict(project_id=pid,platform="Google Play",app_id="com.example"),headers=auth).json()
        return client.post("/api/connectors/sync/"+str(ds["id"]),headers=auth).json()["job_id"]
    for pid in (1,2):
        crawl.execute(start(pid))
    auto.assert_called_once()
    assert resources.mongo_database.predictions_log.count_documents({})==2
    job=start(1)
    def change(*args):
        client.post(url+"/reset-strategy",headers=auth)
        return out
    monkeypatch.setattr(crawl,"call_emotion_tier",change)
    crawl.execute(job)
    assert crawl.jobs.find_one({"_id":job})["status"]=="Cancelled"
    client.put(url+"/config",params={"monitor_strategy":"webhook"},headers=auth)
    assert client.get("/api/monthly-analytics?project_id=1",headers=auth).json()==[]
    assert len(client.get("/api/history?project_id=1",headers=auth).json())==1
    monkeypatch.setattr(crawl,"call_emotion_tier",Mock(side_effect=TierUnavailable()))
    crawl.execute(start(1))
    assert resources.mongo_database.predictions_log.count_documents({})==2
