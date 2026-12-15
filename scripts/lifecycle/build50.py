"""Immutable 50K demo release: verify MLflow content before building in Harbor."""
import os
import json
import hashlib
import urllib.request
from pathlib import Path
from oci import publish_layer, append_files

BUNDLE="c4f676f54f19c062651756b83a52a94164dad77dc1e89e202e4d8e095c886955"
RUNS={"basic":"c9ab62f8c87d42eabfbb8811a6cf185e","pro":"c66c015ade06449db820e95a43904094",
      "vip":"917ca060c83b4d418411b24742c73354","router":"608f0bd8149f4fc296f3022d5c64196c"}
FILES={
 "basic/basic.joblib":"113b5fe4a92a24caaf5f4e4acdeadb747110d4582eafa0941534d1153238d793",
 "pro/pro.pt":"dc18645886970b441b6eceeaa315ff904f88045b16abd112ad9744ad4722ed28",
 "vip/tokenizer_config.json":"8b54ad532ba293be69643d90fbdaa7f440e593d7f1798f83d750adaa9a1cd934",
 "vip/tokenizer.json":"d542861653d0d204783c94395fdf32eef9e800d5fa565a2892c3f1375aa835e9",
 "vip/model.safetensors":"3abf445046064bdfc87888304a3aa9d7fc8e93b04c1c0125e52148aba162c515",
 "vip/config.json":"01dbc6b1dca787c715aaa9106127fad9c2c8a3732c68fb771d82ab1632efb0b9",
 "router.json":"e9f0a56f845b703d7877598f8a4b7e1e0e535d1d6b91cb6aa6bc6f63b79408e7",
}

def read(tier,name,expected):
    url="http://10.43.222.61:5000/api/2.0/mlflow-artifacts/artifacts/3/"+RUNS[tier]+"/artifacts/"+name
    with urllib.request.urlopen(urllib.request.Request(url,headers={"Host":"mlflow:5000"}),timeout=120) as r:
        data=r.read(280000000)
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError("Unverified MLflow artifact: "+name)
    print("Verified",tier,name,flush=True)
    return data

def build(m,c):
    for tier in RUNS:
        read(tier,"bundle.json",BUNDLE)
    policy=json.loads(read("basic","policy.json","d327dbc53249d3b6d83a3b7012b480f7cd0210e17152704200dad2e1b7cd9f18"))
    if policy["bundle"]!=BUNDLE or policy["best"]["threshold"]!=0.95:
        raise ValueError("Unexpected policy")
    runtime=(Path(__file__).parents[1]/"single_emotion/inference.py").read_bytes()
    files={"inference.py":runtime.replace(b"single-15k-v1",b"single-50k-v1")}
    for path,h in FILES.items():
        content=read(path.split(".")[0].split("/")[0],path,h)
        if path!="router.json":
            files["artifacts/"+path]=content
    c["history"]=[dict(created_by="pinned layer "+x["digest"]) for x in m["layers"]]
    return append_files(m,c,files,"single-50k-v1 "+BUNDLE,"app:app")

if __name__=="__main__":
    digest=publish_layer(os.environ.pop("HARBOR_USER"),os.environ.pop("HARBOR_PASS"),
                         "single-50k-"+os.environ["GITHUB_SHA"],build)
    print("Verified Harbor:",digest)
