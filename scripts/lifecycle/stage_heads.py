"""Run locally with KUBECONFIG pointing to the demo only. No plaintext or review IDs."""
from pathlib import Path
from hashlib import sha256
from subprocess import run,check_output
import os
import time

K=["kubectl","--kubeconfig",os.environ["KUBECONFIG"]]
if set(check_output(K+["get","nodes","-o","name"],text=True).split())!={"node/mlops-k3s-demo-server","node/mlops-k3s-demo-agent"}:
    raise SystemExit("Wrong cluster")
K+=["-n","mlops-sentiment","exec","-i","deploy/basic-training","--","python","-c"]
for tier,digest in (("pro","a58f918241a26c26dddd7e9ef90189653f4d98d1df541f8e113323babfe7ae28"),
                    ("vip","8c70705b87ea32000e69ae571fff9663c85a92f1c8e5fb6464bd35c1d7985f19")):
    buf=Path("data/private-heads-50k-v1/"+tier+".npz").read_bytes()
    if sha256(buf).hexdigest()!=digest:
        raise SystemExit("Unverified features")
    program=f"""
from pathlib import Path
import sys,os,hashlib
os.umask(0o077)
p=Path('/private/50k-v1/{tier}.npz')
tmp=p.with_suffix('.part')
if not p.exists():
    with tmp.open('ab') as f:
        while chunk:=sys.stdin.buffer.read(65536):
            f.write(chunk)
    if tmp.stat().st_size=={len(buf)} and hashlib.sha256(tmp.read_bytes()).hexdigest()=='{digest}':
        tmp.rename(p)
"""
    for retry in range(60):
        n=int(check_output(K+[program.split("if not p.exists():")[0]+"""
if p.exists():
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='"""+digest+"""'
    print(-1)
else:
    print(tmp.stat().st_size if tmp.exists() else 0)
"""],text=True))
        print(tier,n,flush=True)
        if n<0: break
        if n>=len(buf): raise SystemExit("Check incomplete file")
        run(K+[program],input=buf[n:n+4194304],timeout=100)
        time.sleep(1)
    else: raise SystemExit("Transfer incomplete")
