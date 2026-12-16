"""GCP runner: pin the artifact by hash and publish the OCI digest as a receipt."""
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.request
from oci import publish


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
    tier = checked("TIER",r"basic|pro|vip")
    image = publish(user,password,rid,version,data,tier)
    receipt = dict(id=rid,version=version,sha256=sha,image=image)
    print("Published",image)
    Path("basic-digest.json").write_text(json.dumps(receipt))


if __name__=="__main__":
    main()
