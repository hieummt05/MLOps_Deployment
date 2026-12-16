"""Public demo ASGI app. Separate process, no platform JWT, DB or administration."""
import csv,io,os,secrets,time
from collections import deque
from threading import Lock,BoundedSemaphore
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse,JSONResponse
from starlette.concurrency import run_in_threadpool
from services.connectors import compare_tiers
from services.routing import auto_route_predict,predict_review_two_tier,TierUnavailable

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
window=deque()
sessions={}
lock=Lock()
bulk=BoundedSemaphore(1)
LIMIT=262144

@app.get("/healthz")
def health():
    if len(os.getenv("PREDICTION_PASSWORD",""))<24: raise HTTPException(503)
    return {"ready":True}

@app.get("/")
def index():
    return HTMLResponse(Path(__file__).with_name("demo.html").read_text(),headers={
        "Cache-Control":"no-store","X-Frame-Options":"DENY",
        "Content-Security-Policy":"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'"
    })

@app.post("/api/{action}")
async def serve(action:str,request:Request):
    if action not in ("login","instant","bulk","compare"): raise HTTPException(404)
    if request.headers.get("content-type")!="text/plain": raise HTTPException(415)
    now=time.monotonic()
    with lock:
        while window and window[0]<now-60: window.popleft()
        if len(window)>=30: raise HTTPException(429)
        window.append(now)
        for key,expire in list(sessions.items()):
            if expire<=now: sessions.pop(key)
        if action!="login" and request.headers.get("authorization") not in sessions: raise HTTPException(401)
    buf=bytearray()
    async for chunk in request.stream():
        if len(buf)+len(chunk)>LIMIT: raise HTTPException(413)
        buf.extend(chunk)
    if action=="login":
        health()
        if not secrets.compare_digest(bytes(buf),os.environ["PREDICTION_PASSWORD"].encode()):
            raise HTTPException(401)
        token="Bearer "+secrets.token_urlsafe(32)
        with lock: sessions[token]=now+900
        return JSONResponse({"session":token},headers={"Cache-Control":"no-store"})
    try:
        text=buf.decode("utf-8-sig")
        if action=="bulk":
            reader=csv.DictReader(io.StringIO(text),strict=True)
            col=next((k for k in ("review","review_text","text","content","raw_text") if k in (reader.fieldnames or [])),None)
            if not col: raise HTTPException(422,"Expected a review or text column")
            rows=[]
            for row in reader:
                if len(rows)>=150: raise HTTPException(413)
                rows.append(row.get(col) or "")
        else: rows=[text]
    except (UnicodeError,csv.Error):
        raise HTTPException(422,"Invalid UTF-8 CSV")
    if not rows or any(not row.strip() or len(row)>2000 for row in rows): raise HTTPException(422)
    if action=="compare": return await run_in_threadpool(compare_tiers,text)
    def predict(row):
        try:
            fn=auto_route_predict if action=="bulk" else predict_review_two_tier
            result=fn(row,"default")
            return {key:result.get(key) for key in ("tier","emotion","confidence","status","model_version")}
        except TierUnavailable:
            if action=="instant": raise HTTPException(503)
            return {"status":"unavailable"}
    if action=="bulk" and not bulk.acquire(False): raise HTTPException(429)
    try:
        results=[]
        for row in rows:
            if await request.is_disconnected(): break
            results.append(await run_in_threadpool(predict,row))
        return results
    finally:
        if action=="bulk": bulk.release()
