from fastapi.testclient import TestClient
from api import public_demo as demo

def test_private_boundary(monkeypatch):
    demo.window.clear()
    monkeypatch.setenv("PREDICTION_PASSWORD","d"*32)
    c=TestClient(demo.app)
    assert c.get("/").status_code==200
    assert c.get("/api/history").status_code==405
    def send(path,text,session=""):
        return c.post("/api/"+path,content=text.encode(),headers={"Content-Type":"text/plain","Authorization":session})
    assert send("instant","hi").status_code==401
    assert send("login","bad").status_code==401
    key=send("login","d"*32).json()["session"]
    for path in ("models","register","train","history","deploy-model"):
        assert send(path,"x",key).status_code==404
    assert send("bulk","text\n"+"hi\n"*151,key).status_code==413
    assert send("bulk","x"*262145,key).status_code==413
    monkeypatch.setattr(demo,"auto_route_predict",lambda r,p: dict(tier="vip",emotion="joy"))
    assert len(send("bulk","text\n"+"hi\n"*150,key).json())==150
    assert send("bulk","name\nvalue",key).status_code==422
    for _ in range(30): res=send("login","bad")
    assert res.status_code==429
