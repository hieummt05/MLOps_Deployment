"""Offline acceptance: no model, cloud, or live database required."""
import csv
import io
from datetime import datetime
from unittest.mock import Mock

from core.security import create_access_token
from db.models import Project
from services import ingestion, predictions, mlops
from services.prediction_fields import EMOTIONS
from workers import crawl


def output():
    return dict(emotion="joy", emotion_labels=["joy"], confidence=.8, status="ok",
                routing=dict(final_tier="basic", attempted_tiers=["basic"]), model_version="v7")


def csv_rows(response):
    assert response.status_code == 200
    return list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_production_only(client, auth, resources, monkeypatch):
    manual = output()
    manual.pop("status")
    model = Mock(return_value=manual)
    monkeypatch.setattr(predictions, "call_emotion_tier", model)
    url = "/api/predict?review_text=good&project_id=1"
    assert client.post(url + "&model_version=Candidate", headers=auth).status_code == 422
    model.assert_not_called()
    for suffix in ("", "&model_version=Production"):
        result = client.post(url + suffix, headers=auth).json()
        assert (result["model_version"], result["status"], result["tier"]) == ("v7", "ok", "basic")
    assert resources.mongo_database.predictions_log.distinct("model_version") == ["v7"]


def test_csv_validates_entire_file_before_routing(client, auth, resources, monkeypatch):
    router = Mock(return_value=output())
    monkeypatch.setattr(ingestion, "auto_route_predict", router)

    def upload(body, pid=1, headers=auth):
        return client.post("/api/analyze-csv", params={"project_id": pid}, headers=headers,
                           files={"file": ("test.csv", body, "text/csv")})

    for body in (b"", b"text\n", b"id\n1", b"text\n\xff", b'text\n"bad', b'text\n"a"x', b'text\nmi"ddle', b"text\none,two"):
        assert upload(body).status_code == 422
    invalid = upload(b"text\n" + b"ok\n" * 150 + b"  \n\n")
    assert invalid.status_code == 422 and "Row 152" in invalid.text and "Row 153" in invalid.text
    alice = {"Authorization": "Bearer " + create_access_token({"sub": "alice"})}
    assert upload(b"text\nok", headers=alice).status_code == 403
    router.assert_not_called()
    log = resources.mongo_database.predictions_log
    assert not log.count_documents({})
    assert ingestion.validate_csv(b'text\n"a ""quoted"" word"')[0][0]["text"] == 'a "quoted" word'
    for column in ingestion.REVIEW_COLUMNS:
        assert ingestion.validate_csv((column + "\nok").encode())[1] == column
    result = upload(b'\xef\xbb\xbftext\n"good,\napp"\n' + b"nice\n" * 150).json()
    assert (result["total"], result["processed"], result["skipped"]) == (151,150,1)
    assert router.call_count == 150 and result["results"][0]["text"] == "good,\napp"
    assert log.count_documents({"project_id":1}) == 150
    assert upload(b"comment\nother", pid=0).status_code == 200
    assert log.count_documents({"project_id":0}) == 1
    assert client.get("/api/monthly-analytics?project_id=1", headers=auth).json() == []


def test_pages_reports_isolation(client, auth, resources):
    log = resources.mongo_database.predictions_log
    when = datetime(2026, 11, 1)
    with resources.session_factory() as db:
        p = db.get(Project, 1)
        p.monitor_strategy, p.source_epoch = "crawler", "new"
        db.commit()
    def add(**fields):
        return log.insert_one(dict(timestamp=when, **fields)).inserted_id

    for i in range(496):
        add(project_id=1, source="csv_upload", text=str(i), emotion="joy")
    add(project_id=1, source="crawler", source_epoch="old", text="oldsource", emotion="joy")
    add(project_id="1", source="crawler", source_epoch="new", text="<script>bad()</script>",
        emotion="joy", emotion_corrected="fear", rating=4)
    add(project_id=1, source="crawler", source_epoch="new", text="ambiguous",
        emotion_labels=["fear", "anger"])
    foreign = add(project_id=2, source="crawler", text="foreign")
    add(project_id=0, source="instant_analysis", user="alice", text="mine")
    add(project_id="0", source="csv_upload", user="admin", text="admin only")
    add(project_id=0, source="crawler", user="alice", text="outside")
    alice = {"Authorization":"Bearer " + create_access_token({"sub":"alice"})}
    def get(url, headers=auth):
        return client.get("/api/" + url, headers=headers)
    assert [r["text"] for r in get("history", alice).json()] == ["mine"]
    assert [r["text"] for r in csv_rows(get("export/global/excel", alice))] == ["mine"]
    assert len(get("history", auth).json()) == 2
    for route in ("history?project_id=1", "export/excel/1", "export/report/1", "hitl-audit?project_id=1"):
        assert get(route, alice).status_code == 403
    assert client.post("/correction", params=dict(project_id=1, prediction_id=str(foreign),
                       corrected_sentiment="joy"), headers=auth).status_code == 404
    assert "emotion_corrected" not in log.find_one({"_id": foreign})
    ids = []
    for page in range(1,11):
        data = get(f"user-history?project_id=1&page={page}").json()
        assert (data["total"], data["page_size"], data["total_pages"]) == (499,50,10)
        ids.extend(r["id"] for r in data["items"])
    assert len(ids) == len(set(ids)) == 499
    assert get("history?project_id=1&page_size=11").status_code == 422
    assert len(csv_rows(get("export/excel/1?scope=history"))) == 499
    assert get("history?project_id=1&page=1&emotion=joy&source=csv_upload").json()["total"] == 496
    assert get("history?project_id=1&scope=monitoring&page=1").json()["total"] == 2
    assert len(csv_rows(get("export/excel/1?scope=monitoring&emotion=fear"))) == 1
    html = get("export/report/1?limit=1&emotion=joy").text
    assert all(label in html for label in EMOTIONS)
    assert "Total reviews: 2" in html and "fear: 1" in html and "unclassified: 1" in html
    assert "&lt;script&gt;" in html and "<script" not in html and "oldsource" not in html
    assert "No monitoring data yet" in get("export/report/2").text


def test_compare_matches_registry(client, auth, monkeypatch):
    monkeypatch.setenv("LIFECYCLE_URL","http://fixture")
    monkeypatch.setattr(mlops, "lifecycle", lambda _: [
        dict(name="Basic",version=1,metrics=dict(accuracy=.76123,macro_f1=.4321)),
        dict(name="Pro",version=1,metrics=dict(accuracy=0,weighted_f1=.9))])
    registry = client.get("/api/models",headers=auth).json()
    url = "/api/models/compare?v1=1&m1_name=Basic&m2_name=Pro&v2="
    data = client.get(url + "1",headers=auth).json()
    for key in ("accuracy","macro_f1"):
        assert data["model1"][key] == registry[0]["metrics"][key]
    assert data["model2"]["accuracy"] == 0 and data["model2"]["macro_f1"] is None
    assert client.get(url + "2",headers=auth).status_code == 404
    monkeypatch.setattr(mlops, "lifecycle", lambda _: {"error": "offline"})
    assert client.get(url + "1", headers=auth).status_code == 502


def test_crawler_counters_reuse_and_human_labels(client, auth, resources, monkeypatch):
    monkeypatch.setattr(crawl.stores, "validate", lambda platform, key: key)
    item = dict(reviewId="r1", content="sample", at=datetime(2026, 11, 5), score=3)
    monkeypatch.setattr(crawl.stores, "collect", lambda *args: [item])
    result = output()
    model = Mock(return_value=result)
    monkeypatch.setattr(crawl, "call_emotion_tier", model)
    monkeypatch.setattr(crawl.http, "get", lambda *args, **kw: Mock(
        json=lambda: dict(tier="basic", model_version=result["model_version"])))
    connector = client.post("/connectors", params=dict(project_id=1,
        platform="Google Play", app_id="test.app"), headers=auth).json()

    def sync(expected):
        job = client.post(f"/connectors/sync/{connector['id']}", headers=auth).json()["job_id"]
        crawl.execute(job)
        data = client.get("/api/connectors/jobs/" + job, headers=auth).json()
        assert data["status"] == "Completed"
        assert data["saved"] == data["inserted"] + data["updated"]
        assert tuple(data[k] for k in ("inserted","updated","skipped","errors")) == expected

    sync((1,0,0,0))
    log = resources.mongo_database.predictions_log
    log.update_one({}, {"$set":{"emotion_corrected":"anger"}})
    target = str(log.find_one()["_id"])
    params = dict(project_id=1, source_epoch="retired", prediction_id=target, corrected_sentiment="fear")
    assert client.post("/correction", params=params, headers=auth).status_code == 409
    assert client.post("/correction/submit-audit", params={**params,"dataset_name":"fixture"},
                       json=[target], headers=auth).status_code == 409
    sync((0,0,1,0))
    assert model.call_count == 1
    item["score"] = 5
    sync((0,1,0,0))
    result["model_version"] = "v8"
    sync((0,1,0,0))
    assert model.call_count == 3
    assert log.find_one()["emotion_corrected"] == "anger"
    assert log.find_one()["model_version"] == "v8"


def test_harvester_count_is_actual_not_requested(client, auth, monkeypatch):
    monkeypatch.setattr(crawl.stores, "validate", lambda platform, key: "test.app")
    scraper = Mock(return_value=([dict(reviewId="r1", content="sample",
                    at=datetime(2026, 1, 1), score=4)], None))
    monkeypatch.setattr(crawl.stores, "reviews", scraper)
    response = client.get("/api/connectors/harvest", params=dict(platform="Google Play",
                          app_id="test.app", limit=999), headers=auth)
    assert response.headers["x-review-count"] == "1"
    assert len(csv_rows(response)) == 1
    assert all(c.kwargs["count"] == 250 for c in scraper.call_args_list)
