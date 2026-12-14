"""GCP runner: pin the artifact by hash and publish the OCI digest as a receipt."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import urllib.request

HOST = "10.43.0.99"
ENGINE = ["podman","--cgroup-manager=cgroupfs","--events-backend=file"]


def checked(key,pattern):
    value = os.environ[key]
    if not re.fullmatch(pattern,value):
        raise ValueError(key)
    return value


def main():
    user = os.environ.pop("HARBOR_USER")
    password = os.environ.pop("HARBOR_PASS")
    rid = checked("REQUEST_ID",r"[a-f0-9]{32}")
    version = checked("VERSION",r"[1-9][0-9]{0,7}")
    key = checked("ARTIFACT",r"[0-9]+/[a-f0-9]{32}/artifacts/weights\.npz")
    sha = checked("EXPECTED",r"[a-f0-9]{64}")
    if int(version)<2:
        raise ValueError("Never rebuild V1")
    url = "http://10.43.222.61:5000/api/2.0/mlflow-artifacts/artifacts/"+key
    with urllib.request.urlopen(urllib.request.Request(url,headers={"Host":"mlflow:5000"}),timeout=40) as r:
        data = r.read(20_000_000)
    if hashlib.sha256(data).hexdigest()!=sha:
        raise ValueError("Artifact digest does not match approved request")
    print("Verified candidate",sha,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        auth = str(Path(tmp)/"auth.json")
        src = Path(tmp)/"build"
        src.mkdir()
        for f in ("Containerfile","candidate.py"):
            shutil.copyfile(Path(__file__).with_name(f),src/f)
        (src/"release.txt").write_text("basic-demo-v"+version)
        (src/"weights.npz").write_bytes(data)
        tag = HOST+"/mlops/model-service:basic-"+rid
        sp.run([*ENGINE,"login","--authfile",auth,"--username",user,"--password-stdin",HOST],
               input=password.encode(),check=True)
        sp.run([*ENGINE,"build","--authfile",auth,"--pull=missing","--tag",tag,str(src)],check=True)
        file = Path(tmp)/"digest"
        sp.run([*ENGINE,"push","--authfile",auth,"--digestfile",str(file),tag,"docker://"+tag],check=True)
        digest = file.read_text().strip()
        if not re.fullmatch("sha256:[a-f0-9]{64}",digest):
            raise ValueError("Invalid digest")
        receipt = dict(id=rid,version=version,sha256=sha,image=digest)
        print("Published",digest)
        Path("basic-digest.json").write_text(json.dumps(receipt))


if __name__=="__main__":
    main()
