"""Bounded synthetic functional benchmark. Separate shadow services, never edit live HPAs."""
import argparse
import os,json,subprocess as sp,time,uuid
from concurrent.futures import ThreadPoolExecutor
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mode", choices=("basic", "pro", "vip", "hpa", "router", "auto95", "auto"))
selected = parser.parse_args().mode
K=["kubectl","--kubeconfig",os.environ["KUBECONFIG"],"-n","mlops-sentiment"]
def out(*args):
    return sp.check_output(K+list(args),text=True,timeout=30)
if set(out("get","nodes","-o","name").split())!={"node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
    raise SystemExit("Wrong cluster")
uid="bench-"+uuid.uuid4().hex[:7]
created=[]
def create(kind,name,spec,api="v1"):
    doc={"apiVersion":api,"kind":kind,"metadata":{"name":name,"labels":{"benchmark":uid}},"spec":spec}
    sp.run(K+["create","-f","-"],input=json.dumps(doc).encode(),check=True,timeout=45)
    created.append((kind,name))

def shadow(tier,source):
    name=uid+"-"+tier
    labels={"app":name,"benchmark":uid}
    original=json.loads(out("get","deployment",source,"-o","json"))["spec"]["template"]["spec"]
    c=original["containers"][0]
    # Pin V1 for every mode even during a separate promotion rehearsal.
    c["image"]="10.43.0.99/mlops/model-service@sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a"
    c["name"]=tier
    c["env"]=[dict(name="MODEL_TIER",value=tier)]
    spec=dict(automountServiceAccountToken=False,containers=[c],imagePullSecrets=[{"name":"demo-pull"}])
    create("Deployment",name,dict(replicas=1,selector={"matchLabels":labels},template=dict(metadata={"labels":labels},spec=spec)),"apps/v1")
    create("Service",name,dict(selector=labels,ports=[{"port":8000}]))
    return name

driver="""
from services import routing as r
from concurrent.futures import ThreadPoolExecutor
import time,math,sys,json
uid,mode,n=sys.argv[1:]
n=int(n)
r.TIER_URLS.update({t:'http://'+uid+'-'+t+':8000' for t in ('basic','pro','vip')})
rows=['I love this app!','Too many ads.','I found the account menu','Really? The login does not work anymore','Great app','Music stops when I turn off the display','I feel very sad','They charged me twice and I cannot cancel']
def call(i):
    start=time.perf_counter()
    txt=rows[i%len(rows)]
    try:
        if mode=='router': result=r.auto_route_predict(txt,'default')
        elif mode.startswith('auto'):
            if mode=='auto95': r.PAIR_THRESHOLDS={}
            result=r.predict_review_two_tier(txt,'default')
        else: result=r.call_emotion_tier('vip' if mode=='hpa' else mode,txt,'default')
        return (time.perf_counter()-start,result.get('status','ok'),'vip' in result.get('routing',{}).get('attempted_tiers',[result['tier']]))
    except r.TierUnavailable:
        return (time.perf_counter()-start,'failed',mode in ['vip','hpa'])
for i in range(8): call(i)
def scheduled(i):
    time.sleep(max(0,start+i/12-time.perf_counter()))
    return call(i)
with ThreadPoolExecutor(2) as pool:
    start=time.perf_counter()
    trials=list(pool.map(scheduled,range(n)))
elapsed=time.perf_counter()-start
lat=sorted(v[0]*1000 for v in trials if v[1]!='failed')
print(json.dumps(dict(mode=mode,n=n,p50=lat[len(lat)//2] if lat else None,p95=lat[math.ceil(.95*len(lat))-1] if lat else None,
    successful_rps=len(lat)/elapsed,errors=n-len(lat),degraded=sum(x[1]=='degraded' for x in trials),vip=sum(x[2] for x in trials))))
"""

def measure(mode):
    samples=[]
    with ThreadPoolExecutor(1) as pool:
        run=pool.submit(sp.run,K+["exec","-i","deploy/backend","--","python","-",uid,mode,"720"],
            input=driver,text=True,stdout=sp.PIPE,timeout=210,check=True)
        while not run.done():
            time.sleep(6)
            try:
                top=out("top","pods","-l","benchmark="+uid,"--no-headers")
                lines=[r.split() for r in top.splitlines() if r.startswith(uid)]
                if len(lines)>=3:
                    samples.append([sum(int(r[1].removesuffix("m")) for r in lines),
                        sum(int(r[2].removesuffix("Mi")) for r in lines),len(lines)])
            except (ValueError,sp.SubprocessError): pass
        info=json.loads(run.result().stdout)
        if samples:
            info.update(cpu_m=round(sum(x[0] for x in samples)/len(samples)),ram_mi=max(x[1] for x in samples),
                        peak_replicas=max(x[2] for x in samples),samples=len(samples))
        print(json.dumps(info),flush=True)

try:
    names=[shadow(t,s) for t,s in [("basic","model-service"),("pro","model-pro"),("vip","model-vip")]]
    for name in names:
        sp.run(K+["rollout","status","deploy/"+name,"--timeout=145s"],timeout=160,check=True)
    for mode in ("vip","hpa"):
        if selected and mode != selected:
            continue
        if mode=="hpa":
            spec=json.loads(out("get","hpa","model-vip-hpa","-o","json"))["spec"]
            spec["scaleTargetRef"]["name"]=names[-1]
            create("HorizontalPodAutoscaler",names[-1],spec,"autoscaling/v2")
        measure(mode)
    if not selected:
        # Restore fixed capacity for the other comparisons.
        sp.run(K+["delete","hpa",names[-1]],check=True)
        created.pop()
        sp.run(K+["scale","deploy/"+names[-1],"--replicas=1"],check=True)
        sp.run(K+["rollout","status","deploy/"+names[-1],"--timeout=90s"],check=True)
    for mode in ("basic","pro","router","auto95","auto"):
        if not selected or mode == selected:
            measure(mode)
finally:
    for kind,name in reversed(created):
        sp.run(K+["delete",kind,name,"--ignore-not-found","--wait=false"],timeout=25)
