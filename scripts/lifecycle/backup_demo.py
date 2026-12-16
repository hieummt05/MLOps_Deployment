"""Private preflight snapshot. Never publish the resulting directory."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess as sp

os.umask(0o077)
root = Path("data/private-backups") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
k = ["kubectl", "--kubeconfig", os.environ["KUBECONFIG"]]
if set(sp.check_output(k+["get","nodes","-o","name"], text=True).split()) != {
    "node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
    raise SystemExit("Wrong cluster")
root.mkdir(parents=True)
print(root, flush=True)

def save(name, cmd):
    path = root/name
    with path.open("xb") as out:
        sp.run(cmd,stdout=out,check=True)
    if not path.stat().st_size:
        raise RuntimeError("Empty backup "+name)
    print(name,path.stat().st_size,flush=True)

ns = k+["-n","mlops-sentiment"]
save("deploy.tar",["git","archive","origin/deploy"])
save("argocd.json",k+["-n","argocd","get","app","mlops-sentiment-gcp","-o","json"])
save("workloads.json",ns+["get","deploy,sts,cm,svc,hpa","-o","json"])
save("terraform.tfstate",["terraform","-chdir=terraform/gcp/environments/demo","state","pull"])
save("postgres.sql",ns+["exec","deploy/postgres","--","sh","-ec",'pg_dumpall -U "$POSTGRES_USER"'])
save("mysql.sql",ns+["exec","deploy/mysql-hitl","--","sh","-ec",'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump --single-transaction --all-databases -uroot --no-tablespaces'])
save("mongo.archive.gz",ns+["exec","deploy/mongodb","--","sh","-ec",'mongodump --archive --gzip --quiet --db sentiment_db --authenticationDatabase admin -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD"'])
import hashlib, shutil, tarfile
local = Path("data/process/models/emotion_single_50k_v1_refit/private-features-50k.npz")
expected=sp.check_output(ns+["exec","deploy/basic-training","--","sha256sum","/private/50k-v1/features.npz"],text=True).split()[0]
if hashlib.sha256(local.read_bytes()).hexdigest()!=expected:
    raise RuntimeError("Cannot substitute feature backup")
shutil.copyfile(local,root/"features.npz")
for tier in ("pro","vip"):
    features=Path("data/private-heads-50k-v1")/(tier+".npz")
    remote=sp.check_output(ns+["exec","deploy/basic-training","--","sha256sum","/private/50k-v1/"+tier+".npz"],text=True).split()[0]
    if hashlib.sha256(features.read_bytes()).hexdigest()!=remote: raise ValueError("Feature mismatch")
    shutil.copyfile(features,root/features.name)
save("release.tar.gz",ns+["exec","deploy/basic-training","--","tar","--exclude=*.npz","-czf","-","-C","/private","50k-v1"])
with tarfile.open(root/"release.tar.gz") as archive:
    assert archive.getnames()
for file in sp.check_output(ns+["exec","deploy/basic-training","--","find","/private/50k-v1","-name","weights.npz"],text=True).splitlines():
    directory=Path(file).parent.name
    if not __import__("re").fullmatch("demo_((basic|pro|vip)_)?[0-9a-f]{32}",directory):
        raise RuntimeError("Unexpected candidate path")
    path=root/(directory+".npz")
    cmd=ns+["exec","deploy/basic-training","--"]
    checksum=sp.check_output(cmd+["sha256sum",file],text=True).split()[0]
    with path.open("xb") as dst:
        for index in range(128):
            for attempt in range(4):
                part=sp.run(cmd+["dd","if="+file,"bs=512K","count=1","skip="+str(index),"status=none"],stdout=sp.PIPE)
                if part.returncode==0:
                    break
            part.check_returncode()
            dst.write(part.stdout)
            if len(part.stdout)<524288:
                break
    assert hashlib.sha256(path.read_bytes()).hexdigest()==checksum
    print(directory,"verified",flush=True)
print("Snapshot complete")
