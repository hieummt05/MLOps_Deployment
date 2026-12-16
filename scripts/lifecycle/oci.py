"""Append a numeric Basic overlay to the existing pinned OCI manifest in Harbor."""
import base64
import gzip
import hashlib
import http.client
import io
import json
from pathlib import Path
import ssl
import tarfile
from urllib.parse import urlsplit

HOST = "10.43.0.99"
REPO = "mlops/model-service"
BASE = "sha256:624744608db6c01989e19a8efc7052cf6d230822dc605f31d2f85cf7d47863cc"
BASIC_BASE = "sha256:12001bc9bddb0dc345ea5ac9cac3192cd6c8a6ca746c9f90e33433d26ea3541a"
ROOT = "/v2/"+REPO+"/"
OCI = "application/vnd.oci.image.manifest.v1+json"


def digest(data):
    return "sha256:"+hashlib.sha256(data).hexdigest()


def overlay(manifest,config,weights,version,tier='basic'):
    if len(config["rootfs"]["diff_ids"])!=len(manifest["layers"]):
        raise ValueError("Base diff ids do not match layers")
    config["history"] = [dict(created_by="pinned V1 layer "+x["digest"]) for x in manifest["layers"]]
    files = {"tier.txt":tier.encode(),"candidate.py":Path(__file__).with_name("candidate.py").read_bytes(),
             "release.txt":("single-50k-v"+version).encode(),"weights.npz":weights}
    return append_files(manifest,config,files,tier+" "+version+" gated numeric overlay","candidate:app")


def append_files(manifest,config,files,description,entry):
    stream = io.BytesIO()
    with tarfile.open(mode="w",fileobj=stream) as archive:
        for name,content in files.items():
            item = tarfile.TarInfo("app/"+name)
            item.size = len(content)
            item.mode = 0o444
            archive.addfile(item,io.BytesIO(content))
    layer = stream.getvalue()
    compressed = gzip.compress(layer,compresslevel=3,mtime=0)
    config.setdefault("history",[]).append(dict(created_by=description))
    config["rootfs"]["diff_ids"].append(digest(layer))
    config["config"]["Cmd"] = ["uvicorn",entry,"--host","0.0.0.0","--port","8000","--no-access-log"]
    cfg = json.dumps(config,separators=(",",":")).encode()
    manifest["config"].update(digest=digest(cfg),size=len(cfg))
    manifest["layers"].append(dict(mediaType="application/vnd.oci.image.layer.v1.tar+gzip",
                                    size=len(compressed),digest=digest(compressed)))
    return cfg,compressed,json.dumps(manifest,separators=(",",":")).encode()


def publish(user,password,rid,version,weights,tier='basic'):
    return publish_layer(user,password,tier+"-"+rid,lambda m,c:overlay(m,c,weights,version,tier),base=BASIC_BASE)


def publish_layer(user,password,tag,build,base=BASE):
    context = ssl.create_default_context(cafile="/etc/containers/certs.d/"+HOST+"/ca.crt")
    auth = "Basic "+base64.b64encode((user+":"+password).encode()).decode()

    def fetch(method,path,data=None,typ="application/octet-stream"):
        conn = http.client.HTTPSConnection(HOST,context=context,timeout=100)
        try:
            conn.request(method,path,body=data,headers={"Authorization":auth,"Content-Type":typ,
                         "Accept":OCI if "/manifests/" in path else "*/*"})
            r = conn.getresponse()
            body = r.read()
            if not 200<=r.status<300:
                raise ValueError(f"Harbor {method} {path.split('?')[0]}: HTTP {r.status}")
            return body,r.headers
        finally:
            conn.close()

    auth = "Bearer "+json.loads(fetch("GET","/service/token?service=harbor-registry&scope=repository:"+REPO+":pull,push")[0])["token"]
    raw = fetch("GET",ROOT+"manifests/"+base)[0]
    manifest = json.loads(raw)
    cfg = fetch("GET",ROOT+"blobs/"+manifest["config"]["digest"])[0]
    if digest(raw)!=base or digest(cfg)!=manifest["config"]["digest"]:
        raise ValueError("Unexpected V1 content")
    config,layer,updated = build(manifest,json.loads(cfg))
    for data in (config,layer):
        loc = urlsplit(fetch("POST",ROOT+"blobs/uploads/",b"")[1]["Location"])
        if not loc.path.startswith(ROOT+"blobs/uploads/"):
            raise ValueError("Unexpected upload location")
        path = loc.path+"?"+(loc.query+"&" if loc.query else "")+"digest="+digest(data)
        fetch("PUT",path,data)
    dest = ROOT+"manifests/"+tag
    fetch("PUT",dest,updated,OCI)
    if fetch("GET",dest)[0]!=updated:
        raise ValueError("Harbor digest mismatch")
    return digest(updated)
