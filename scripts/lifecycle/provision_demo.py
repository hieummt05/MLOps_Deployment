"""Provision two independent random secrets. Do not print or persist credentials."""
from base64 import b64decode
import json,os,secrets,subprocess as sp,sys
repo="hieummt05/MLOps_Deployment"
k=["kubectl","--kubeconfig",os.environ["KUBECONFIG"]]
if set(sp.check_output(k+["get","nodes","-o","name"],text=True).split())!={"node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
    raise SystemExit("Not demo K3s")
k+=["-n","mlops-sentiment"]
def ensure(name,key):
    obj=json.loads(sp.check_output(k+["get","secret",name,"-o","json"]))
    if key in obj["data"]:
        return b64decode(obj["data"][key])
    value=secrets.token_urlsafe(40)
    payload=dict(metadata=dict(resourceVersion=obj["metadata"]["resourceVersion"]),stringData={key:value})
    sp.run(k+["patch","secret",name,"--type=merge","--patch-file=/dev/stdin"],input=json.dumps(payload).encode(),check=True,stderr=sp.DEVNULL)
    return value.encode()
if sys.argv[1]=="init":
    ensure("backend-env","DEMO_ADMIN_INVITE")
    key=ensure("demo-lifecycle","release")
    sp.run(["gh","secret","set","GCP_RELEASE_KEY","-R",repo],input=key,check=True)
elif sys.argv[1]=="gateway":
    # Never reuse the invite or platform JWT for the isolated predictions app.
    if not sp.check_output(k+["get","secret","prediction-demo","--ignore-not-found","-o","name"]):
        sp.run(k+["create","secret","generic","prediction-demo","--from-file=password=/dev/stdin"],
            input=secrets.token_urlsafe(36).encode(),check=True,stderr=sp.DEVNULL)
elif sys.argv[1]=="address":
    ip=sp.check_output(k+["get","service","release-operator","-o","jsonpath={.spec.clusterIP}"],text=True)
    if not ip.startswith("10.43."): raise SystemExit("Unexpected ClusterIP")
    sp.run(["gh","variable","set","GCP_OPERATOR_IP","-R",repo,"--body",ip],check=True)
else: raise SystemExit("Specify init, gateway or address")
