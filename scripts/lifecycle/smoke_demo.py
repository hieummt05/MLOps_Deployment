"""Synthetic smoke inside the private GCP backend; prints no credentials or comments."""
import secrets,os,time,requests,sys
root="http://127.0.0.1:8000/api"
s=requests.Session()
def api(method,path,**kwargs):
    r=s.request(method,root+path,timeout=120,**kwargs)
    if not r.ok: raise RuntimeError((path,r.status_code))
    return r.json()
def post(path,**params): return api("POST",path,params=params)

name="qa_"+secrets.token_hex(6)
credentials=dict(username=name,password=secrets.token_urlsafe(24))
for bad in ("","invalid"):
    assert s.post(root+"/register",data={**credentials,"invite":bad},timeout=15).status_code==403
assert api("POST","/register",data={**credentials,"invite":os.environ["DEMO_ADMIN_INVITE"]})["role"]=="admin"
# Keep the audit trail and project, but leave no privileged QA account.
import atexit

@atexit.register
def revoke_qa():
    from db.runtime import runtime, SessionLocal
    from db.models import User
    runtime.initialize()
    with SessionLocal() as db:
        qa = db.query(User).filter_by(username=name).with_for_update().one()
        if qa.role.startswith("demo:"):
            qa.role = "user"
            db.commit()
            print("QA privileges revoked", flush=True)

token=api("POST","/login",data=credentials)
assert token["role"]=="admin"
s.headers["Authorization"]="Bearer "+token["access_token"]
models=api("GET","/models")
assert {r["name"] for r in models if r["current_stage"]=="Production"}=={"Emotion-50K-"+t for t in ("basic","pro","vip")}
print("Registration, login and registry OK",flush=True)
old=api("GET","/history",params={"project_id":1})
print("Legacy crawler in History",sum(r.get("source_epoch")=="legacy-crawler-1" for r in old),
      "active months",len(api("GET","/monthly-analytics",params={"project_id":1})),flush=True)
p=post("/projects",name=name,monitor_type="webhook")
pid=p["id"]
url="/projects/"+str(pid)
api("PATCH",url,params={"name":name+" test"})
assert api("GET",url)["api_key"]==p["api_key"]
assert not api("GET","/monthly-analytics",params={"project_id":pid})
post(url+"/model-config",apply_mode="auto")
for text in ["Too many ads.","App is so bad"]:
    result=post("/predict",review_text=text,project_id=pid)
    assert len(result["emotion_labels"])==1
    print(result["routing"],flush=True)
batch=api("POST","/analyze-csv",params={"apply_mode":"router","project_id":pid},files={"file":("sample.csv","text\nGreat app\nI cannot log in\nThis is sad\n")})
assert batch["processed"]==3 and all(len(row["routing"]["attempted_tiers"])==1 for row in batch["results"])
print("Bulk:",batch["tier_distribution"],flush=True)
comparison=api("GET","/compare-tiers",params={"review_text":"I love this app"})
assert len(comparison)==3 and all(row["status"]=="ok" for row in comparison.values())
print("Compare:",[(t,row["version"],row["http_ms"]) for t,row in comparison.items()],flush=True)
assert not api("GET","/monthly-analytics",params={"project_id":pid})
api("POST","/collect/"+p["uuid"],json={"api_key":p["api_key"],"text":"I love this app","rating":5})
for _ in range(15):
    time.sleep(2)
    if api("GET","/monthly-analytics",params={"project_id":pid}): break
else: raise RuntimeError("No webhook monitoring data")
post(url+"/reset-strategy")
assert not api("GET","/monthly-analytics",params={"project_id":pid})
print("Webhook isolation OK",flush=True)
for platform,key in [("App Store","324684580"),("Google Play","com.spotify.music")]:
    r=s.get(root+"/connectors/validate",params={"platform":platform,"app_id":key},timeout=60)
    print(platform,"lookup",r.status_code,flush=True)
    if not r.ok: continue
    ds=post("/connectors",project_id=pid,platform=platform,app_id=key)
    sync="/connectors/sync/"+str(ds["id"])
    job=post(sync)["job_id"]
    status="/connectors/jobs/"+job
    first=api("GET",status)
    if first["status"] in ("Pending","Running"):
        assert post(sync)["job_id"]==job
    for _ in range(20):
        time.sleep(2)
        poll=api("GET",status)
        if poll["saved"] or poll["status"] not in ("Running","Pending"): break
    print(platform,"processed",poll["processed"],"saved",poll["saved"],poll.get("message"),flush=True)
    print(platform,"job",api("GET",status)["status"],flush=True)
    post(url+"/reset-strategy")
    print(platform,"after reset",api("GET",status)["status"],flush=True)
    assert not api("GET","/monthly-analytics",params={"project_id":pid})
print("Smoke finished; QA workspace",pid)
